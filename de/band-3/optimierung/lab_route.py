"""Map one C# HDL core and time a registered ECP5 out-of-context harness.

The only clock port is Clock. The harness launches every other input and
captures every output. Cell counts are from a separate core-only synthesis.
Timing is for the harness, not package pins or board-level paths.
"""
from collections import Counter
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
import re

from buffer_timing import synthesize
from map_fpga import map_design


TOP = "LabBench"
TARGET = "ECP5 45k CABGA381 speed 6 OOC"


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", value):
        raise ValueError(f"invalid identifier {value!r}")
    return value


def boundary(meta):
    """Use numbered harness pins so even keyword-like logical names work."""
    top = identifier(meta["verilog"]["top"])
    ports = meta["ports"]
    if top == TOP or "Clock" not in ports:
        raise ValueError("expected separate core and input Clock")
    pins, nets, moves, connections = [], [], [], []
    labels = {}
    seen = set()
    for i, key in enumerate(sorted(ports)):
        port = ports[key]
        pin = identifier(port["verilog"])
        width, incoming = port["width"], port["input"]
        if (type(width) is not int or width < 1 or type(incoming) is not bool
                or pin in seen):
            raise ValueError(f"invalid port {key}")
        seen.add(pin)
        if key == "Clock":
            if width != 1 or not incoming:
                raise ValueError("Clock must be a one-bit input")
            pins.append("input Clock")
            signal = "Clock"
        else:
            width_text = f"[{width-1}:0] " if width > 1 else ""
            alias, signal = f"pin_{i}", f"link_{i}"
            labels[alias] = key
            if incoming:
                pins.append(f"input {width_text}{alias}")
                nets.append(f"reg {width_text}{signal};")
                moves.append(f"{signal} <= {alias};")
            else:
                pins.append(f"output reg {width_text}{alias}")
                nets.append(f"wire {width_text}{signal};")
                moves.append(f"{alias} <= {signal};")
        connections.append(f".{pin}({signal})")
    if not any(not p["input"] for p in ports.values()):
        raise ValueError("no outputs to capture")
    rtl = ("module " + TOP + "(\n  " + ",\n  ".join(pins) + "\n);\n  " +
           "\n  ".join(nets) + "\n  always @(posedge Clock) begin\n    " +
           "\n    ".join(moves) + "\n  end\n  " + top + " device(\n    " +
           ",\n    ".join(connections) + "\n  );\nendmodule\n")
    return rtl, labels


def registers(bench, labels, ports):
    """Count surviving boundary FFs by connectivity, not synthesis names."""
    pins = bench["ports"]
    if set(pins) != set(labels) | {"Clock"}:
        raise ValueError("unexpected harness pins")
    clock = pins["Clock"]["bits"]
    if len(clock) != 1 or pins["Clock"]["direction"] != "input":
        raise ValueError("invalid harness clock")
    inputs, outputs = {}, {}
    for alias, key in labels.items():
        pin, spec = pins[alias], ports[key]
        direction = "input" if spec["input"] else "output"
        if pin["direction"] != direction or len(pin["bits"]) != spec["width"]:
            raise ValueError(f"wrong harness connection for {key}")
        group = inputs if spec["input"] else outputs
        for bit in pin["bits"]:
            if bit not in ("0", "1"):
                group.setdefault(bit, key)

    launch, capture = {}, {}
    driven = set()
    count = 0
    for name, cell in bench["cells"].items():
        if cell["type"] != "TRELLIS_FF":
            continue
        count += 1
        conn = cell["connections"]
        if conn["CLK"] != clock:
            raise ValueError("unexpected clock domain")
        q, = conn["Q"]
        d, = conn["DI"]
        if d in inputs:
            launch[name] = "launch_" + inputs[d]
        if q in outputs:
            capture[name] = "capture_" + outputs[q]
            driven.add(q)
    if driven != set(outputs) or launch.keys() & capture.keys():
        raise ValueError("unregistered output or missing stage")
    return launch, capture, count


def number(value):
    return type(value) in (float, int) and isfinite(value)


def summarize(report, seed, mhz, bench_ff, labels):
    """Check the routed register count and reconstruct the path in ns."""
    used = report["utilization"]["TRELLIS_FF"]["used"]
    if type(used) is not int or used != bench_ff:
        raise ValueError("routed FF count does not match the harness")
    if set(report["fmax"]) != {"Clock"}:
        raise ValueError("expected only the Clock domain")
    freq = report["fmax"]["Clock"]
    achieved, target = freq["achieved"], freq["constraint"]
    if (not number(achieved) or achieved <= 0 or not number(target)
            or not isclose(target, mhz, rel_tol=1e-6)):
        raise ValueError("invalid or unexpected clock frequency")
    paths = [p["path"] for p in report["critical_paths"]
             if p["from"] == p["to"] == "posedge Clock"]
    if len(paths) != 1 or len(paths[0]) < 3:
        raise ValueError("expected a single internal critical path")
    path = paths[0]
    if path[0]["type"] != "clk-to-q" or path[-1]["type"] != "setup":
        raise ValueError("wrong path endpoints")
    totals = Counter()
    for i, step in enumerate(path):
        delay, kind = step["delay"], step["type"]
        if not number(delay) or delay < 0:
            raise ValueError("invalid arc delay")
        if 0 < i < len(path) - 1 and kind not in ("routing", "logic"):
            raise ValueError("unexpected internal arc")
        if i and step["from"]["cell"] != path[i-1]["to"]["cell"]:
            raise ValueError("disconnected path")
        totals[kind] += delay
    critical = sum(totals.values())
    if not totals["routing"] or not isclose(critical, 1000 / achieved, abs_tol=0.001):
        raise ValueError("path and reported frequency disagree")
    source, end = path[0]["from"], path[-1]["to"]
    slack = 1000 / mhz - critical
    return dict(seed=seed, fmaxMHz=round(achieved, 3), criticalNs=round(critical, 3),
                routingNs=round(totals["routing"], 3), slackNs=round(slack, 3),
                met=slack >= 0, start=labels.get(source["cell"], "internal"),
                end=labels.get(end["cell"], "internal"), endPort=end["port"])


def measure(export, tools, name, mhz=50, seeds=(1, 2, 3)):
    """Run all requested seeds, retaining timing misses for comparison."""
    identifier(name)
    seeds = tuple(seeds)
    if not number(mhz) or mhz <= 0:
        raise ValueError("expected positive target MHz")
    if (not seeds or any(type(s) is not int or s < 0 for s in seeds)
            or len(set(seeds)) != len(seeds)):
        raise ValueError("expected distinct non-negative integer seeds")
    export = Path(export)
    meta = json.loads((export / "export.json").read_bytes())
    shell, labels = boundary(meta)
    core = map_design(export, tools, name)
    sources = [f"{name}-{i}.v" for i in range(len(core["rtl"]))]
    stage = name + "-bench"
    (tools.work / (stage + ".v")).write_bytes(shell.encode())
    bench = synthesize(tools, stage, sources + [stage + ".v"], TOP)
    launch, capture, bench_ff = registers(bench, labels, meta["ports"])
    routes = []
    for seed in seeds:
        run = f"{name}-route-{seed}"
        tools.run(run, "nextpnr-ecp5", [
            "--45k", "--package", "CABGA381", "--speed", "6", "--out-of-context",
            "--freq", str(mhz), "--seed", seed, "--json", stage + ".json",
            "--timing-allow-fail", "--report", run + ".json"], timeout=180)
        report = json.loads((tools.work / (run + ".json")).read_bytes())
        routes.append(summarize(report, seed, mhz, bench_ff, launch | capture))

    cells = Counter(core["cells"])
    ports = meta["ports"]
    return dict(target=TARGET, targetMHz=mhz, rtl=core["rtl"],
                wrapper=sha256(shell.encode()).hexdigest(), cells=dict(cells),
                coreFF=cells["TRELLIS_FF"], coreLUT4=cells["LUT4"],
                coreDSP=cells["MULT18X18D"], coreBRAM=cells["DP16KD"],
                launchBits=sum(p["width"] for p in ports.values() if p["input"]) - 1,
                captureBits=sum(p["width"] for p in ports.values() if not p["input"]),
                launchFF=len(launch), captureFF=len(capture), benchFF=bench_ff,
                routes=routes)
