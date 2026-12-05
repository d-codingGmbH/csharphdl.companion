#!/usr/bin/env python3
"""EX-019: check a fictional profile's form, not an FPGA or board."""
import argparse
import copy
import json
from pathlib import Path

PROFILE = Path(__file__).with_name("board-profile.json")
META = {
    "example": "EX-019", "kind": "fictional-board-profile",
    "profile": "demo-fpga-100mhz", "device": None, "package": None,
    "clock_hz": 100000000, "voltage_v": "3.3", "io_standard": "LVCMOS33",
    "reset": "synchronous-active-high", "external_input_min_max": None,
    "external_output_min_max": None,
}
PORTS = {
    "clock": ("input", "PIN_CLK"), "reset": ("input", "PIN_RESET"),
    "in_valid": ("input", "PIN_IN_VALID"), "in_ready": ("output", "PIN_IN_READY"),
    "out_valid": ("output", "PIN_OUT_VALID"), "out_ready": ("input", "PIN_OUT_READY"),
}
for bit in range(8):
    PORTS[f"in_data[{bit}]"] = ("input", f"PIN_IN_DATA_{bit}")
    PORTS[f"out_data[{bit}]"] = ("output", f"PIN_OUT_DATA_{bit}")


def check(profile):
    if not isinstance(profile, dict):
        return ["profile must be an object"]
    problems = []
    for key, expected in META.items():
        if key not in profile or profile[key] != expected:
            problems.append(f"profile field mismatch: {key}")
    ports = profile.get("ports")
    if not isinstance(ports, list):
        return problems + ["port inventory missing"]
    seen = {}
    pins = set()
    for item in ports:
        if not isinstance(item, dict):
            problems.append("invalid port entry")
            continue
        signal, pin = item.get("signal"), item.get("pin")
        if not isinstance(signal, str) or not isinstance(pin, str):
            problems.append("invalid signal or pin")
            continue
        if signal in seen:
            problems.append(f"duplicate signal: {signal}")
        seen[signal] = item
        if pin in pins:
            problems.append(f"duplicate pin: {pin}")
        pins.add(pin)
        if signal not in PORTS:
            problems.append(f"unexpected signal: {signal}")
            continue
        direction, expected_pin = PORTS[signal]
        if item.get("direction") != direction:
            problems.append(f"direction mismatch: {signal}")
        if pin != expected_pin:
            problems.append(f"pin mismatch: {signal}")
    for signal in sorted(set(PORTS) - set(seen)):
        problems.append(f"missing signal: {signal}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", choices=("duplicate-pin", "missing-port", "wrong-direction"),
                        help="mutate the loaded profile in memory only")
    args = parser.parse_args()
    try:
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("FAIL: profile unavailable or invalid; host check only")
        return 1
    if args.inject_fault:
        profile = copy.deepcopy(profile)
        try:
            ports = profile["ports"]
            if args.inject_fault == "duplicate-pin":
                target = next(p for p in ports if p["signal"] == "in_data[1]")
                target["pin"] = "PIN_IN_DATA_0"
            elif args.inject_fault == "missing-port":
                target = next(p for p in ports if p["signal"] == "out_ready")
                ports.remove(target)
            else:
                target = next(p for p in ports if p["signal"] == "in_ready")
                target["direction"] = "input"
        except (KeyError, TypeError, StopIteration):
            print("FAIL: cannot inject fault into invalid profile; host check only")
            return 1
    problems = check(profile)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}; host check only")
        return 1
    print("PASS: EX-019 fictional profile inventory matches; host check only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
