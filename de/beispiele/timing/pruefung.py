#!/usr/bin/env python3
"""EX-018: calculate a fictional timing example, not a timing-tool result."""
import argparse
import copy
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

SOURCE = Path(__file__).with_name("faelle.json")
# Independent hand-derived reference values, ordered arrival/required/slack.
EXPECTED = {
    "A": (("10.00", "9.80", "-0.20"), ("0.80", "0.45", "0.35")),
    "B": (("8.80", "9.80", "1.00"), ("0.65", "0.45", "0.20")),
}
EXPECTED_COMMON = {
    "period": "10.00", "capture_minus_launch_skew": "0.20",
    "setup_uncertainty": "0.10", "hold_uncertainty": "0.05",
    "clock_to_q_max": "1.00", "clock_to_q_min": "0.30",
    "setup_time": "0.30", "hold_time": "0.20",
}
EXPECTED_PATHS = {"A": ("9.00", "0.50"), "B": ("7.80", "0.35")}


def calculate(common, path):
    d = Decimal
    skew = d(common["capture_minus_launch_skew"])
    setup_arrival = d(common["clock_to_q_max"]) + d(path["data_max"])
    setup_required = (d(common["period"]) + skew - d(common["setup_uncertainty"])
                      - d(common["setup_time"]))
    hold_arrival = d(common["clock_to_q_min"]) + d(path["data_min"])
    hold_required = skew + d(common["hold_uncertainty"]) + d(common["hold_time"])
    return ((setup_arrival, setup_required, setup_required - setup_arrival),
            (hold_arrival, hold_required, hold_arrival - hold_required))


def check(document):
    if not isinstance(document, dict) or (document.get("example"),
            document.get("kind"), document.get("unit")) != (
                "EX-018", "fictional-single-path", "ns"):
        return ["example identity mismatch"]
    common = document.get("common")
    paths = document.get("paths")
    if common != EXPECTED_COMMON:
        return ["common parameters mismatch"]
    if not isinstance(paths, list) or len(paths) != 2:
        return ["path inventory mismatch"]
    by_name = {}
    for path in paths:
        if not isinstance(path, dict) or path.get("name") not in EXPECTED or path["name"] in by_name:
            return ["path inventory mismatch"]
        by_name[path["name"]] = path
    problems = []
    for name in ("A", "B"):
        path = by_name[name]
        if (path.get("data_max"), path.get("data_min")) != EXPECTED_PATHS[name]:
            problems.append(f"{name}: path parameters mismatch")
        try:
            actual = calculate(common, path)
        except (KeyError, TypeError, ValueError, InvalidOperation):
            problems.append(f"{name}: invalid numeric input")
            continue
        expected = tuple(tuple(Decimal(v) for v in row) for row in EXPECTED[name])
        if actual != expected:
            problems.append(f"{name}: timing results mismatch")
        else:
            print(f"{name}: setup slack {actual[0][2]:+.2f} ns; "
                  f"hold slack {actual[1][2]:+.2f} ns")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", action="store_true",
                        help="change the B minimum path delay in memory")
    args = parser.parse_args()
    try:
        document = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("FAIL: case data unavailable or invalid; host calculation only")
        return 1
    if args.inject_fault:
        document = copy.deepcopy(document)
        try:
            case = next(p for p in document["paths"] if p["name"] == "B")
            case["data_min"] = "0.05"
        except (KeyError, TypeError, StopIteration):
            print("FAIL: cannot inject fault into invalid cases; host calculation only")
            return 1
    problems = check(document)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}; host calculation only")
        return 1
    print("PASS: EX-018 matches independent expected values; host calculation only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
