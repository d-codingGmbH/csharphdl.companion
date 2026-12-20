"""EX-157. Isolate the core cost, then time both interfaces on one clock."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


INPUTS = {"Clock": 1, "Reset": 1, "InValid": 1, "OutReady": 1, "Data": 8}
OUTPUTS = {"InReady": 1, "OutValid": 1, "Value": 8}


def wrapper(top, ports):
    """Launch all non-clock inputs and capture all outputs at the next edge."""
    expected = {key: (key in INPUTS, width) for key, width in (INPUTS | OUTPUTS).items()}
    if expected != {key: (p["input"], p["width"]) for key, p in ports.items()}:
        raise ValueError("unexpected EX-157 interface")
    wires = dict(Clock="Clock", Reset="rst", InValid="iv", OutReady="rd",
                 Data="d", InReady="accept", OutValid="valid", Value="word")
    pins = ",\n    ".join(f".{ports[key]['verilog']}({wire})" for key, wire in wires.items())
    return f"""module BufferBench(
  input Clock, Reset, InValid, OutReady, input [7:0] Data,
  output reg InReady, OutValid, output reg [7:0] Value
);
  reg rst, iv, rd;
  reg [7:0] d;
  wire accept, valid;
  wire [7:0] word;
  always @(posedge Clock) begin
    rst <= Reset;
    iv <= InValid;
    rd <= OutReady;
    d <= Data;
    InReady <= accept;
    OutValid <= valid;
    Value <= word;
  end
  {top} device(
    {pins}
  );
endmodule
"""


def synthesize(tools, stage, sources, top):
    script = (f"read_verilog {' '.join(sources)}; "
              f"synth_ecp5 -top {top} -noiopad -json {stage}.json; "
              "check -assert; scc -expect 0")
    tools.run(stage, "yosys", ["-p", script])
    return json.loads((tools.work / (stage + ".json")).read_text())["modules"][top]


def captures(bench):
    """Find capture FFs by their Q connections, independent of cell naming."""
    drivers = {c["connections"]["Q"][0]: key for key, c in bench["cells"].items()
               if c["type"] == "TRELLIS_FF"}
    groups = {}
    for port, width in OUTPUTS.items():
        group = "reverse" if port == "InReady" else "forward"
        bits = bench["ports"][port]["bits"]
        if len(bits) != width:
            raise ValueError(f"{port}: unexpected width")
        for bit in bits:
            groups[drivers[bit]] = group
    if len(groups) != sum(OUTPUTS.values()):
        raise ValueError("output registers merged")
    return groups


def summarize(report, groups, seed):
    clock = "posedge Clock"
    paths = [p["path"] for p in report["critical_paths"] if p["from"] == p["to"] == clock]
    path, = paths
    critical = sum(step["delay"] for step in path)
    frequency = report["fmax"]["Clock"]
    if frequency["constraint"] != 100 or abs(1000 / frequency["achieved"] - critical) > 0.001:
        raise ValueError("unexpected clock or inconsistent critical path")
    arrivals = {}
    for net in report["detailed_net_timings"]:
        if net["event"] != clock:
            continue
        for endpoint in net["endpoints"]:
            cell = endpoint["cell"]
            if cell in groups and endpoint["event"] == clock:
                arrivals[cell] = max(arrivals.get(cell, 0), endpoint["delay"][1])
    if arrivals.keys() != groups.keys():
        raise ValueError("missing output timing")
    result = dict(seed=seed, fmaxMHz=round(frequency["achieved"], 3),
                  criticalNs=round(critical, 3),
                  criticalGroup=groups.get(path[-1]["to"]["cell"], "core"),
                  criticalPort=path[-1]["to"]["port"],
                  criticalSteps=[dict(kind=step["type"], ns=round(step["delay"], 3))
                                 for step in path])
    for group in ("forward", "reverse"):
        latest = max(t for cell, t in arrivals.items() if groups[cell] == group)
        result[group + "Ns"] = round(latest, 3)
    return result


def measure(export, tools, name):
    """Run after simulation, using an isolated work directory and the same RTL."""
    if name not in ("Bypass", "Registered"):
        raise ValueError(name)
    export = Path(export)
    meta = json.loads((export / "export.json").read_text())
    rtl = meta["verilog"]
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", rtl["top"]):
        raise ValueError("unexpected top name")
    sources = []
    for i, record in enumerate(rtl["files"]):
        content = (export / "verilog" / record["path"]).read_bytes()
        if sha256(content).hexdigest() != record["sha256"]:
            raise ValueError("Verilog digest mismatch")
        sources.append(f"{name}-source-{i}.v")
        (tools.work / sources[-1]).write_bytes(content)
    core = synthesize(tools, name + "-core", sources, rtl["top"])
    cells = Counter(c["type"] for c in core["cells"].values())
    shell = wrapper(rtl["top"], meta["ports"]).encode()
    filename = name + "-bench.v"
    (tools.work / filename).write_bytes(shell)
    bench = synthesize(tools, name + "-bench", [*sources, filename], "BufferBench")
    groups = captures(bench)
    routes = []
    for seed in (1, 2, 3):
        stage = f"{name}-route-{seed}"
        tools.run(stage, "nextpnr-ecp5", [
            "--45k", "--package", "CABGA381", "--speed", "6", "--out-of-context",
            "--freq", "100", "--seed", seed, "--json", name + "-bench.json",
            "--detailed-timing-report", "--report", stage + ".json"])
        report = json.loads((tools.work / (stage + ".json")).read_text())
        if report["utilization"]["TRELLIS_FF"]["used"] != cells["TRELLIS_FF"] + 21:
            raise ValueError("unexpected number of boundary registers")
        routes.append(summarize(report, groups, seed))
    return dict(target="ECP5 45k CABGA381 speed 6 OOC", targetMHz=100,
                rtl=[r["sha256"] for r in rtl["files"]], wrapper=sha256(shell).hexdigest(),
                coreFF=cells["TRELLIS_FF"], coreLUT4=cells["LUT4"], boundaryFF=21,
                routes=routes)
