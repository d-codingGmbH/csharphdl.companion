"""Read the actual exported design, then count cells in a mapped ECP5 netlist."""
from collections import Counter
import json
from pathlib import Path
import re

from hashlib import sha256


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def map_design(export, tools, name, options=""):
    meta = json.loads((export / "export.json").read_text())["verilog"]
    top = meta["top"]
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", top + name):
        raise ValueError("unexpected module name")
    files = []
    hashes = []
    for i, record in enumerate(meta["files"]):
        source = export / "verilog" / record["path"]
        if digest(source) != record["sha256"]:
            raise ValueError("Verilog digest")
        target = tools.work / f"{name}-{i}.v"
        target.write_bytes(source.read_bytes())
        files.append(target.name)
        hashes.append(digest(target))
    script = (f"read_verilog -DSYNTHESIS {' '.join(files)}; "
              f"synth_ecp5 -top {top} -noiopad {options} -json {name}.json; "
              "check -assert; scc -expect 0")
    log = tools.run(name, "yosys", ["-Q", "-T", "-p", script])
    warnings = [s for s in log.splitlines() if "Warning:" in s]
    netlist = tools.work / f"{name}.json"
    cells = json.loads(netlist.read_text())["modules"][top]["cells"]
    count = Counter(c["type"] for c in cells.values())
    if not count:
        raise ValueError("empty design")
    return dict(cells=dict(count), rtl=hashes, netlist=digest(netlist),
                command=script, warnings=warnings)
