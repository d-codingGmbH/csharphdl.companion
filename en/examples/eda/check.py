#!/usr/bin/env python3
"""EX-016: Check a didactic manifest, not an EDA toolchain."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = ROOT / "examples/eda/manifest.json"
PROFILE = {"id": "conceptual-eda-1", "revision": 1, "tool": None,
           "tool_version": None, "device": None}
CONFIG = {"id": "lp01-e0-8bit", "project": "LP-01", "contract": "E0",
          "data_width_bits": 8, "clock_edge": "rising",
          "reset": "synchronous-active-high"}
INPUTS = {
    "pseudocode": "examples/measurement-station/baseline.pseudo",
    "verification-plan": "examples/measurement-station/verification.md",
}
STAGES = ("elaboration-export", "synthesis", "implementation-timing", "board-test")


def check(manifest):
    """Return diagnostics. Known input paths are used; manifest paths are not executed."""
    problems = []
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]
    if manifest.get("example") != "EX-016" or manifest.get("purpose") != "didactic-plan-only":
        problems.append("example or purpose mismatch")
    if manifest.get("profile") != PROFILE:
        problems.append("profile identity mismatch")
    if manifest.get("configuration") != CONFIG:
        problems.append("configuration identity mismatch")
    stages = manifest.get("stages")
    if stages != [{"name": name, "status": "planned", "artifact": None} for name in STAGES]:
        problems.append("stage plan mismatch")
    inputs = manifest.get("inputs")
    if not isinstance(inputs, list) or len(inputs) != len(INPUTS):
        problems.append("input inventory mismatch")
        return problems
    by_role = {}
    for entry in inputs:
        if not isinstance(entry, dict) or entry.get("role") not in INPUTS or entry.get("role") in by_role:
            problems.append("input inventory mismatch")
            return problems
        by_role[entry["role"]] = entry
    if set(by_role) != set(INPUTS):
        problems.append("input inventory mismatch")
        return problems
    for role, expected_path in INPUTS.items():
        entry = by_role[role]
        if entry.get("path") != expected_path:
            problems.append(f"{role}: path mismatch")
            continue
        expected_hash = entry.get("sha256")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64 or any(
                c not in "0123456789abcdef" for c in expected_hash):
            problems.append(f"{role}: invalid SHA-256")
            continue
        try:
            actual_hash = hashlib.sha256((ROOT / expected_path).read_bytes()).hexdigest()
        except OSError:
            problems.append(f"{role}: input unavailable")
            continue
        if actual_hash != expected_hash:
            problems.append(f"{role}: SHA-256 mismatch")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST,
                        help="manifest to inspect; input paths remain relative to the book root")
    parser.add_argument("--inject-fault", action="store_true",
                        help="replace the pseudocode hash in memory with an incorrect value")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"FAIL: manifest unavailable or invalid ({type(exc).__name__}); host check only")
        return 1
    if args.inject_fault:
        # Force a reproducible wrong expectation, without touching the input or manifest.
        if not isinstance(manifest, dict) or not isinstance(manifest.get("inputs"), list):
            print("FAIL: cannot inject fault into invalid input inventory; host check only")
            return 1
        for entry in manifest["inputs"]:
            if isinstance(entry, dict) and entry.get("role") == "pseudocode":
                entry["sha256"] = "0" * 64
                break
        else:
            print("FAIL: cannot inject fault; pseudocode missing; host check only")
            return 1
    problems = check(manifest)
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}; host check only")
        return 1
    print("PASS: EX-016 planned input identities match; host check only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
