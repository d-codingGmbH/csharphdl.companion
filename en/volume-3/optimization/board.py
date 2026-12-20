"""Recompute the Arty summaries from four raw UART captures, entirely offline."""
import json
from math import isclose
from pathlib import Path
from arty.enable.meter import compare
from arty.monitor.evaluate import evaluate

HERE = Path(__file__).resolve().parent / "arty"


def same(observed, expected, path):
    if isinstance(expected, dict) and observed.keys() == expected.keys():
        for key in expected:
            same(observed[key], expected[key], path + "/" + key)
    elif isinstance(expected, list) and len(observed) == len(expected):
        for i, value in enumerate(expected):
            same(observed[i], value, f"{path}/{i}")
    elif isinstance(expected, float):
        if not isclose(observed, expected, abs_tol=1e-10, rel_tol=1e-10):
            raise ValueError((path, observed, expected))
    elif observed != expected:
        raise ValueError((path, observed, expected))


if __name__ == "__main__":
    for name in ("series", "repeat"):
        folder = HERE / "monitor"
        report = evaluate((folder / f"{name}.bin").read_bytes())
        same(report, json.loads((folder / f"{name}.json").read_bytes()), name)
        print(name, report["frames"], "frames", report["first"], "to", report["last"])
    folder = HERE / "enable"
    report = compare(*( (folder / f"{name}.bin").read_bytes() for name in ("first", "second")))
    same(report, json.loads((folder / "comparison.json").read_bytes()), "enable")
    print("enable", report["direction"], "threshold (mW)", report["threshold_mW"])
    print("pJ/useful byte", report.get("difference_pJ_per_useful_byte", "inconclusive"))
