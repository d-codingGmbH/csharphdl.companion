"""EX-147, EX-148, EX-156 and EX-156-W7. Edges and windows, no FPGA required."""
import argparse
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import subprocess
import tempfile

from serial import measure, replay
from variants import VARIANTS, CONTROLLER, changed, removed
from events import events

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / "beispiele"
CORE = EXAMPLES / "rv32i-kern"
PROGRAM = EXAMPLES / "lp02-programmspur/programm.json"


def same(actual, expected):
    if actual != expected:
        raise ValueError(f"{actual!r} != {expected!r}")


def windows():
    sums = list(accumulate((3, 1, 4, 1, 5, 9, 2, 6)))
    same(sums, [3, 4, 8, 9, 14, 23, 25, 31])
    print("EX-147", sums)
    for name, cycles, mhz in (("A", 56, 100), ("B", 48, 96)):
        print(name, cycles / 40, "cycles/instruction,", 1000 * cycles / mhz, "ns")

    producers = {}
    edges = []
    for op, reads, write in (("L", (1,), 5), ("A", (5, 2), 6), ("B", (6, 0), None)):
        edges.extend((producers[r], op, r) for r in reads if r and r in producers)
        if write:
            producers[write] = op
    same(edges, [("L", "A", 5), ("A", "B", 6)])
    print("EX-148 (producer, consumer, register)", edges)
    for name, cost, cycles, clocks in (("P", 580, 88, [100, 96, 110]),
                                      ("Q", 620, 80, [105, 92, 100])):
        times = [1000 * cycles / mhz for mhz in clocks]
        print("EX-156", name, "ns", [round(t, 2) for t in times],
              "eligible", cost <= 600 and max(times) <= 1000)


def load(baseline=False):
    data = json.loads((HERE / "serial.json").read_bytes())
    program = json.loads(PROGRAM.read_bytes())
    trace = events(data, program)
    predicted = json.loads((HERE / "wait-seven.json").read_bytes())
    if not baseline:
        store, = [e for e in trace if e["TransactionId"] == "pc20" and e["Operation"] == "store"]
        store["ResponseCycles"] = 7
        same(sum(e.get("ResponseCycles", 0) for e in trace), 7)
    options = json.loads((HERE / "options.json").read_bytes())
    measured = json.loads((HERE / "observations.json").read_bytes())
    same(sha256(b"".join(int(w["word"], 16).to_bytes(4, "little")
                         for w in program)).hexdigest(), predicted["binarySha256"])
    pc = int(data["storePC"], 16)
    paths = json.loads((CORE / "sources.json").read_bytes())
    sources = {p: (EXAMPLES / p).read_text(encoding="utf-8") for p in paths}
    cases = []
    for name in VARIANTS:
        controller = changed(sources[CONTROLLER], name)
        row = measured["variants"][name]
        same(sha256(controller.encode()).hexdigest(), row["controller"])
        timeline = replay(data["path"], name, pc, {"waits": 7})
        same(timeline, row["events"])
        summary = measure(timeline, pc)
        results = [summary[field] for field in predicted["metrics"]]
        same(results, predicted["expected"][name])
        same(results, row["observed"])
        print("EX-156-W7", name, "request, accept, waits, JAL, trap", *results)
        # Compare recorded Professional model experiments with the serial timeline.
        comparison = options[name]
        cells = comparison["cells"]
        same(cells["base"]["cycles"], results[3])
        same(cells["base"]["store"], results[1])
        for cell in cells.values():
            same(cell["ns"], 1000 * cell["cycles"] // predicted["clockMHz"])
        short = cells["base"]["cycles"] - cells["A"]["cycles"]
        long = cells["B"]["cycles"] - cells["AB"]["cycles"]
        same(short - long, comparison["interactionCycles"])
        print(name, "cycles saved by a second slot, short/long fetch", short, long)
        skip = removed(name)
        cases.append(dict(Name=name, ProgramId=data["program"] if baseline else predicted["case"],
                          Decode=int(1 not in skip), Pause=int(4 not in skip),
                          Sources={**sources, CONTROLLER: controller}, Events=trace))
    return cases


def exchange(cases, destination):
    destination = destination.resolve()
    destination.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "cases.json"
        source.write_text(json.dumps(cases), encoding="utf-8")
        subprocess.run(["dotnet", "run", "--project", "Exchange.csproj", "--",
                        source, destination], cwd=HERE, check=True)
    for item in cases:
        archive = destination / (item["Name"] + ".json")
        print(archive.name, sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exchange", type=Path, help="write four SDK archives to a new folder")
    parser.add_argument("--baseline", action="store_true", help="export EX-128 with two waits instead of W7")
    args = parser.parse_args()
    if args.baseline and not args.exchange:
        parser.error("--baseline requires --exchange")
    windows()
    cases = load(args.baseline)
    if args.exchange:
        exchange(cases, args.exchange)
