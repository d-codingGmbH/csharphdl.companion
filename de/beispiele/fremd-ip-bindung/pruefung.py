"""Validate the deliberately narrow EX-082 manifest; no HDL tool is invoked."""
import argparse
import copy
import json
from pathlib import Path

EXPECTED_ORDER = ["xor_types", "xor_generic", "xor_generic.rtl", "wrapper"]
EXPECTED_FIELDS = {"profile", "library", "entity", "architecture", "generic_width", "source_order", "ports"}

def validate(manifest):
    if set(manifest) != EXPECTED_FIELDS:
        raise ValueError("unexpected or missing manifest fields")
    if manifest["profile"] != "EX-082-fictional":
        raise ValueError("unknown profile")
    if manifest["library"] != "teach_lib":
        raise ValueError("missing or incorrect library binding")
    if manifest["entity"] != "xor_generic" or manifest["architecture"] != "rtl":
        raise ValueError("entity or architecture mismatch")
    if type(manifest["generic_width"]) is not int or manifest["generic_width"] != 8:
        raise ValueError("generic width must select 8")
    if manifest["source_order"] != EXPECTED_ORDER:
        raise ValueError("source dependency order mismatch")
    ports = manifest["ports"]
    if set(ports) != {"x", "y"}:
        raise ValueError("missing or unexpected port")
    for name, direction in (("x", "in"), ("y", "out")):
        p = ports[name]
        if set(p) != {"direction", "width", "source_bit_for_target_bit"}:
            raise ValueError("port fields mismatch")
        if p["direction"] != direction or type(p["width"]) is not int or p["width"] != 8:
            raise ValueError("port direction or width mismatch")
        bits = p["source_bit_for_target_bit"]
        if any(type(bit) is not int for bit in bits) or bits != list(range(8)):
            raise ValueError("port bit mapping mismatch")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-fault", choices=["width", "bit-order", "library", "generic", "architecture", "order"])
    args = parser.parse_args()
    manifest = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))
    manifest = copy.deepcopy(manifest)
    if args.inject_fault == "width": manifest["ports"]["x"]["width"] = 7
    if args.inject_fault == "bit-order": manifest["ports"]["x"]["source_bit_for_target_bit"] = list(reversed(range(8)))
    if args.inject_fault == "library": manifest["library"] = "missing_lib"
    if args.inject_fault == "generic": manifest["generic_width"] = 16
    if args.inject_fault == "architecture": manifest["architecture"] = "other"
    if args.inject_fault == "order": manifest["source_order"][0:2] = reversed(manifest["source_order"][0:2])
    try:
        validate(manifest)
    except (ValueError, TypeError, KeyError) as error:
        print(f"FAIL: {error}; fictional manifest only")
        return 1
    print("PASS: fictional EX-082 binding manifest; no HDL or tool executed")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
