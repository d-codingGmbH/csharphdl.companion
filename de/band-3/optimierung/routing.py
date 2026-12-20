"""EX-185–190. Internal LP-02 system paths. Delays in ns, frequencies in MHz."""
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import median

BASE = Path(__file__).resolve().parent / "routing"
VARIANTS = ("LP-02", "LP-02-A", "LP-02-B", "LP-02-C")


def internal(report):
    paths = [p["path"] for p in report["critical_paths"]
             if p["from"] == p["to"] == "posedge Clock"]
    if len(paths) != 1:
        raise ValueError("ambiguous or missing Clock path")
    path = paths[0]
    totals = dict.fromkeys(("clk-to-q", "routing", "logic", "setup"), 0.0)
    nets = []
    for arc in path:
        kind, delay = arc["type"], arc["delay"]
        if kind not in totals or not isfinite(delay) or delay < 0:
            raise ValueError("invalid arc")
        totals[kind] += delay
        if kind == "routing":
            nets.append((delay, len(nets) + 1, arc["net"],
                         arc["from"]["loc"], arc["to"]["loc"]))
    if path[0]["type"] != "clk-to-q" or path[-1]["type"] != "setup":
        raise ValueError("endpoints")
    total = sum(totals.values())
    clock = report["fmax"]["Clock"]
    if total <= 0 or clock["constraint"] != 25 or not isclose(
            1000 / total, clock["achieved"], abs_tol=0.0001):
        raise ValueError("frequency inconsistent with path")
    longest = sorted(nets, key=lambda a: -a[0])[:3]
    return dict(totals, total=total, percent=100 * totals["routing"] / total,
                longest=longest, hypothesis=total - 0.2 * sum(a[0] for a in longest),
                slack_ps=[25000 - round(1000 * total) - reserve for reserve in (100, 600)])


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"digest mismatch: {path.name}")
    return json.loads(data)


def evaluate(manifest):
    checked(BASE.parent / "implementation.json", manifest["implementationSha256"])
    runs = {}
    for entry in manifest["reports"]:
        name, seed = entry["variant"], entry["seed"]
        key = (name, seed)
        if name not in VARIANTS or seed not in (1, 2, 3) or key in runs:
            raise ValueError("unexpected run")
        if entry["path"] != f"{name}/seed-{seed}.json":
            raise ValueError("provenance")
        runs[key] = internal(checked(BASE / entry["path"], entry["portableSha256"]))
    if len(runs) != 12:
        raise ValueError("missing seed")
    return runs


if __name__ == "__main__":
    runs = evaluate(json.loads((BASE / "manifest.json").read_bytes()))
    for name in VARIANTS:
        times = []
        for seed in range(1, 4):
            run = runs[name, seed]
            times.append(run["total"])
            print(name, seed, json.dumps(run))
        print(name, "max, median, span (ns)", max(times), median(times),
              max(times) - min(times))
