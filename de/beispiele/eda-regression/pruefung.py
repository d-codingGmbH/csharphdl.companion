#!/usr/bin/env python3
"""EX-021: orchestrate five teaching host checks, not an EDA toolchain."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
STAGES = (
    ("EX-016", "beispiele/eda/pruefung.py"),
    ("EX-017", "beispiele/synthese/pruefung.py"),
    ("EX-018", "beispiele/timing/pruefung.py"),
    ("EX-019", "beispiele/fpga/pruefung.py"),
    ("EX-020", "beispiele/asic/pruefung.py"),
)
STAGE_TIMEOUT = 30
SELF_TEST_TIMEOUT = len(STAGES) * STAGE_TIMEOUT + 10


def run_stages(inject_fault):
    for name, path in STAGES:
        print(f"STAGE {name} START", flush=True)
        command = [sys.executable, str(ROOT / path)]
        if inject_fault and name == "EX-018":
            command.append("--inject-fault")
        try:
            result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    errors="replace", timeout=STAGE_TIMEOUT, check=False)
        except subprocess.TimeoutExpired:
            print(f"STAGE {name} FAIL timeout after {STAGE_TIMEOUT}s; host check only")
            return 1
        except OSError as exc:
            print(f"STAGE {name} FAIL process unavailable ({type(exc).__name__}); host check only")
            return 1
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.returncode != 0:
            print(f"STAGE {name} FAIL exit {result.returncode}; host check only")
            return 1
        print(f"STAGE {name} PASS")
    print("PASS: EX-021 five host checks completed; host checks only")
    return 0


def stage_lines(output):
    return [line for line in output.splitlines() if line.startswith("STAGE ")]


def self_test():
    expected_normal = []
    for name, _ in STAGES:
        expected_normal.extend((f"STAGE {name} START", f"STAGE {name} PASS"))
    expected_fault = ["STAGE EX-016 START", "STAGE EX-016 PASS",
                      "STAGE EX-017 START", "STAGE EX-017 PASS",
                      "STAGE EX-018 START", "STAGE EX-018 FAIL exit 1; host check only"]
    for label, args, expected_exit, expected_stages in (
            ("normal", [], 0, expected_normal),
            ("injected", ["--inject-fault"], 1, expected_fault)):
        try:
            result = subprocess.run([sys.executable, str(Path(__file__).resolve()), *args],
                                    cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, errors="replace", timeout=SELF_TEST_TIMEOUT,
                                    check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL: EX-021 {label} self-test process ({type(exc).__name__})")
            return 1
        fault_diagnostics = ("FAIL: B: path parameters mismatch; host calculation only",
                             "FAIL: B: timing results mismatch; host calculation only")
        diagnostics_missing = label == "injected" and any(
            line not in result.stdout.splitlines() for line in fault_diagnostics)
        if (result.returncode != expected_exit or stage_lines(result.stdout) != expected_stages
                or diagnostics_missing):
            print(f"FAIL: EX-021 {label} self-test unexpected exit or stage sequence")
            if result.stdout:
                print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
            return 1
    print("PASS: EX-021 self-test verified normal run and failure propagation")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inject-fault", action="store_true",
                      help="inject the existing in-memory EX-018 fault and stop on failure")
    mode.add_argument("--self-test", action="store_true",
                      help="verify both the successful run and the expected failure path")
    args = parser.parse_args()
    return self_test() if args.self_test else run_stages(args.inject_fault)


if __name__ == "__main__":
    raise SystemExit(main())
