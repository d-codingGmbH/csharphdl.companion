#!/usr/bin/env python3
"""EX-020: validate a fictional ASIC handoff plan, not actual deliverables."""
import argparse
import copy
import json
from pathlib import Path

MANIFEST = Path(__file__).with_name("uebergabe.json")
ROLES = {"rtl-export", "interface-contract", "timing-constraints",
         "technology-profile", "verification-plan", "report-index"}
EXPECTED_CONFIG = {
    "project": "LP-01", "data_width_bits": 8, "clock_mhz": 100,
    "pdk": None, "library_set": None,
    "external_input_min_max": None, "external_output_min_max": None,
}
EXPECTED_INTERFACE = {
    "project": "LP-01", "data_width_bits": 8, "clock_edge": "rising",
    "reset": "synchronous-active-high", "ready_path": "out_ready-to-in_ready",
    "reset_transfer_policy": "abort-and-count-none",
}


def check(manifest):
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]
    problems = []
    if (manifest.get("example"), manifest.get("kind"), manifest.get("profile")) != (
            "EX-020", "fictional-asic-handoff-plan", "lp01-asic-plan-1"):
        problems.append("plan identity mismatch")
    config = manifest.get("configuration")
    contract = manifest.get("interface_contract")
    if config != EXPECTED_CONFIG:
        problems.append("configuration mismatch")
    if contract != EXPECTED_INTERFACE:
        problems.append("interface contract mismatch")
    if (isinstance(config, dict) and isinstance(contract, dict) and
            (config.get("project"), config.get("data_width_bits")) !=
            (contract.get("project"), contract.get("data_width_bits"))):
        problems.append("configuration and interface contract disagree")
    entries = manifest.get("deliverables")
    if not isinstance(entries, list):
        return problems + ["deliverable inventory missing"]
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("role"), str):
            problems.append("invalid deliverable entry")
            continue
        role = entry["role"]
        if role in seen:
            problems.append(f"duplicate deliverable role: {role}")
        seen.add(role)
        if role not in ROLES:
            problems.append(f"unexpected deliverable role: {role}")
        if (set(entry) != {"role", "status", "artifact"} or
                entry.get("status") != "planned" or entry.get("artifact") is not None):
            problems.append(f"unsupported deliverable claim: {role}")
    for role in sorted(ROLES - seen):
        problems.append(f"missing deliverable role: {role}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", choices=("missing-artifact", "contract-mismatch", "false-delivery"),
                        help="mutate the loaded plan in memory only")
    args = parser.parse_args()
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("FAIL: plan unavailable or invalid; host check only")
        return 1
    if args.inject_fault:
        manifest = copy.deepcopy(manifest)
        try:
            if args.inject_fault == "missing-artifact":
                entries = manifest["deliverables"]
                item = next(item for item in entries if item["role"] == "rtl-export")
                entries.remove(item)
            elif args.inject_fault == "contract-mismatch":
                manifest["interface_contract"]["data_width_bits"] = 16
            else:
                item = next(item for item in manifest["deliverables"] if item["role"] == "rtl-export")
                item["status"] = "delivered"
        except (KeyError, TypeError, StopIteration):
            print("FAIL: cannot inject fault into invalid plan; host check only")
            return 1
    problems = check(manifest)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}; host check only")
        return 1
    print("PASS: EX-020 fictional handoff plan is consistent; host check only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
