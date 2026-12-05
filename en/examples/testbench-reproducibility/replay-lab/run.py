"""Replay a common FIFO stimulus in a native simulator, Icarus and GHDL."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from benches import verilog, vhdl
from scenario import expected, stimuli

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent.parent
OUTPUTS = ("InReady", "OutValid", "OutData")
MUTATION = {"Hw.Drive(OutData, Hw.Q(Head))": "Hw.Drive(OutData, Hw.Q(Head) ^ Hw.U<W8>(1))"}


def invoke(args, directory, accepted=(0,)):
    result = subprocess.run(args, cwd=directory, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=120)
    if result.returncode not in accepted:
        raise RuntimeError(f"{args[0]} exited with {result.returncode}:\n{result.stdout}")
    return result


def native(dotnet, runner, rows, mutant, folder):
    source = (HERE / "Fifo.cs").relative_to(EXAMPLES).as_posix()
    samples = expected(rows)
    steps = []
    for edge, row in enumerate(rows):
        _, rise, _, pre = samples[2 * edge]
        _, _, _, post = samples[2 * edge + 1]
        steps += [dict(time=rise - 2, set=row),
                  dict(time=rise, set={"Clock": 1}, before=pre, expect=post),
                  dict(time=rise + 10, set={"Clock": 0})]
    job = dict(model="Book.PortableFifo.Fifo", sources=[source, "csharp-hdl/Widths.cs"],
               export=str(folder), cases=[dict(inputs={}, steps=steps)])
    if mutant:
        job["replacements"] = {source: MUTATION}
    path = folder / "job.json"
    path.write_text(json.dumps(job))
    run = invoke([dotnet, str(runner), str(EXAMPLES), str(path)], folder, (0, 2))
    report = json.loads(run.stdout)
    if run.returncode == 0:
        if report["status"] != "pass" or report["result"]["checks"] != sum(len(s[3]) for s in samples):
            raise ValueError("Incomplete native replay")
        return None
    d = report["diagnostic"]
    if report["status"] != "mismatch" or d["code"] != "BOOK_EXPECTATION_MISMATCH":
        raise ValueError("Unexpected native diagnostic")
    rise = int(d["time"])
    return ((rise - 10) // 20, rise, d["phase"], d["port"], d["expected"], d["actual"])


def hdl_trace(language, rows, folder, tools):
    meta = json.loads((folder / "export.json").read_text())
    source = [str(folder / language / f["path"]) for f in meta[language]["files"]]
    if language == "verilog":
        bench = folder / "bench.v"
        bench.write_text(verilog(meta, rows))
        invoke([tools.iverilog, "-g2012", "-s", "book_fifo_bench", "-o", "fifo.vvp", *source, str(bench)], folder)
        log = invoke([tools.vvp, "fifo.vvp"], folder).stdout
    else:
        bench = folder / "bench.vhd"
        bench.write_text(vhdl(meta, rows))
        # Package declarations must be analyzed before the exported entity.
        packages = {"chdl_rules.vhd": 0, "chdl_m15_rules.vhd": 1}
        for path in [*sorted(source, key=lambda p: packages.get(Path(p).name, 2)), str(bench)]:
            invoke([tools.ghdl, "-a", "--std=08", path], folder)
        invoke([tools.ghdl, "-e", "--std=08", "book_fifo_bench"], folder)
        log = invoke([tools.ghdl, "-r", "--std=08", "book_fifo_bench", "--assert-level=error"], folder).stdout
    (folder / (language + "-samples.txt")).write_text(log)
    pattern = r"\bS (\d+) (\d+) (\S) (\S) (\S{8})(?:\s|$)"
    observed = re.findall(pattern, log)
    samples = expected(rows)
    if len(observed) != len(samples):
        raise ValueError(f"{language}: expected {len(samples)} samples, got {len(observed)}")
    first = None
    for (edge, rise, phase, ports), (index, time, *bits) in zip(samples, observed):
        physical = rise + (1 if phase == "Settled" else -1)
        if int(index) != edge or int(time) != physical:
            raise ValueError(f"{language}: unexpected sampling coordinate {index}, {time}")
        for port, word in zip(OUTPUTS, bits):
            if port in ports:
                if set(word) - {"0", "1"}:
                    raise ValueError(f"{language}: {port} contains a nonbinary value at {time} fs")
                actual = int(word, 2)
                if first is None and actual != ports[port]:
                    first = (edge, rise, phase, port, ports[port], actual)
    return first


def experiment(label, rows, mutant, wanted, tools, runner, workspace):
    folder = workspace / label
    folder.mkdir()
    (folder / "stimulus.json").write_text(json.dumps(rows, indent=2) + "\n")
    outcomes = {"native": native(tools.dotnet, runner, rows, mutant, folder)}
    for route in ("verilog", "vhdl"):
        outcomes[route] = hdl_trace(route, rows, folder, tools)
    if any(value != wanted for value in outcomes.values()):
        raise RuntimeError(f"{label}: expected {wanted}; observed {outcomes}")
    if wanted is None:
        print(f"{label}: {len(rows)} edges, native / Icarus / GHDL OK")
    else:
        edge, rise, phase, port, expect, actual = wanted
        print(f"{label}: {len(rows)} edges, native / Icarus / GHDL: edge {edge}, "
              f"{phase} at {rise} fs, {port} expected {expect:02X}, actual {actual:02X}; HDL sample {rise+1} fs")
    return outcomes["native"]


def run(tools, workspace):
    practice = next(p for p in (EXAMPLES / "praxis-listings", EXAMPLES / "practical-listings") if p.is_dir())
    project = practice / "Runner" / "Runner.csproj"
    invoke([tools.dotnet, "restore", str(project)], practice)
    invoke([tools.dotnet, "build", str(project), "-c", "Release", "--no-restore", "-p:UseSharedCompilation=false"], practice)
    runner = project.parent / "bin" / "Release" / "net10.0" / "Runner.dll"
    rows = json.loads(tools.replay.read_text()) if tools.replay else stimuli()
    expected(rows)
    experiment("clean-full", rows, False, None, tools, runner, workspace)
    signature = (1, 30, "Settled", "OutData", 0x2e, 0x2f)
    observed = experiment("fault-full", rows, True, signature, tools, runner, workspace)
    prefix = rows[:observed[0] + 1]
    experiment("fault-prefix", prefix, True, observed, tools, runner, workspace)
    simplified = [dict(prefix[0], InData=0), *prefix[1:]]
    experiment("fault-reduced", simplified, True, observed, tools, runner, workspace)
    experiment("clean-reduced", simplified, False, None, tools, runner, workspace)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for tool in ("dotnet", "iverilog", "vvp", "ghdl"):
        parser.add_argument("--" + tool, default=tool, help=f"path to {tool}")
    parser.add_argument("--replay", type=Path, help="use a saved stimulus.json for the same counterexample")
    parser.add_argument("--output", type=Path, help="retain jobs, exports and samples in a new directory")
    args = parser.parse_args()
    if args.output:
        workspace = args.output.resolve()
        workspace.mkdir(parents=True, exist_ok=False)
        run(args, workspace)
    else:
        with tempfile.TemporaryDirectory() as directory:
            run(args, Path(directory))


if __name__ == "__main__":
    main()
