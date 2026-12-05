#!/usr/bin/env python3
"""EX-017: check fictional report facts, not a synthesizer or HDL exporter."""
import argparse
import copy
import json
from pathlib import Path

REPORT = Path(__file__).with_name("bericht.json")
EXPECTED_WIDTHS = (4, 8)
EXPECTED_DIAGNOSTICS = {"COMBINATIONAL_READY_PATH", "SYNCHRONOUS_VALID_RESET"}


def check(report):
    problems = []
    if not isinstance(report, dict):
        return ["report must be an object"]
    if (report.get("example"), report.get("kind"), report.get("source"),
            report.get("tool"), report.get("target")) != (
            "EX-017", "fictional-teaching-report", "export.pseudo", None, None):
        problems.append("report identity mismatch")
    cases = report.get("cases")
    if not isinstance(cases, list) or len(cases) != len(EXPECTED_WIDTHS):
        return problems + ["case inventory mismatch"]
    by_width = {}
    for case in cases:
        if not isinstance(case, dict) or type(case.get("width")) is not int:
            return problems + ["invalid case"]
        width = case["width"]
        if width not in EXPECTED_WIDTHS or width in by_width:
            return problems + ["case inventory mismatch"]
        by_width[width] = case
    for width in EXPECTED_WIDTHS:
        case = by_width[width]
        # Independently derived from the specification: pending is one bit,
        # data has WIDTH bits. This is not a mapped resource count.
        bits = case.get("declared_state_bits")
        if type(bits) is not int or bits != width + 1:
            problems.append(f"width {width}: declared state bits mismatch")
        diagnoses = case.get("diagnostics")
        if (not isinstance(diagnoses, list) or
                any(not isinstance(item, str) for item in diagnoses) or
                len(diagnoses) != len(EXPECTED_DIAGNOSTICS) or
                set(diagnoses) != EXPECTED_DIAGNOSTICS):
            problems.append(f"width {width}: diagnostic inventory mismatch")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", action="store_true",
                        help="remove the width-8 ready-path diagnostic in memory")
    args = parser.parse_args()
    try:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("FAIL: report unavailable or invalid; host check only")
        return 1
    if args.inject_fault:
        report = copy.deepcopy(report)
        try:
            case = next(c for c in report["cases"] if c["width"] == 8)
            case["diagnostics"].remove("COMBINATIONAL_READY_PATH")
        except (TypeError, KeyError, StopIteration, ValueError):
            print("FAIL: cannot inject fault into invalid report; host check only")
            return 1
    problems = check(report)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}; host check only")
        return 1
    print("PASS: EX-017 fictional report matches expected cases; host check only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
