#!/usr/bin/env python3
"""EX-026 executes scoped host checks; no HDL, C# HDL, or EDA execution."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent.parent
IDS = ("foreign-vhdl", "foreign-verilog", "semantic-host", "fictional-netlist")
REAL = ("real_hdl", "csharp_hdl", "real_netlist", "cosim", "timing")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def load_matrix():
    data = (BASE / "matrix.json").read_bytes()
    if len(data) > 65536:
        raise ValueError("matrix too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("invalid number: " + value)))


def validate(matrix):
    if not isinstance(matrix, dict) or set(matrix) != {"profile", "oracle", "rows"}:
        raise ValueError("invalid matrix fields")
    if matrix["profile"] != "EX-026 XOR8 binary" or matrix["oracle"] != "255-x":
        raise ValueError("unsupported profile or oracle")
    rows = matrix["rows"]
    if not isinstance(rows, list) or len(rows) != len(IDS):
        raise ValueError("expected four profile rows")
    expected_keys = {"id", "width", "domain", "clock", "reset", "host", *REAL}
    for row, expected_id in zip(rows, IDS):
        if not isinstance(row, dict) or set(row) != expected_keys or row["id"] != expected_id:
            raise ValueError(f"missing, reordered, or invalid row {expected_id}")
        if type(row["width"]) is not int or row["width"] != 8:
            raise ValueError(f"{expected_id}: unsupported width")
        if (row["domain"], row["clock"], row["reset"], row["host"]) != ("binary", "none", "none", "planned"):
            raise ValueError(f"{expected_id}: unsupported profile or predeclared host result")
        for field in REAL:
            if row[field] != "not-run":
                raise ValueError(f"{expected_id}: forbidden claimed result {field}={row[field]}")


def child(path, args, expected_marker):
    command = [sys.executable, str(ROOT / path), *args]
    try:
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                                timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"host child failed to run: {exc}") from exc
    if result.returncode != 0 or expected_marker not in result.stdout:
        raise ValueError(f"host child failed: {path} exit={result.returncode}; {result.stdout.strip()} {result.stderr.strip()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-fault", choices=("bad-status", "wrong-function", "child-failure"))
    args = parser.parse_args()
    try:
        matrix = load_matrix()
        if args.inject_fault == "bad-status":
            matrix["rows"][0]["real_hdl"] = "pass"  # in-memory false claim
        validate(matrix)
        vhdl_args = ["--route", "vhdl"]
        if args.inject_fault == "child-failure":
            vhdl_args += ["--inject-fault", "mask"]
        child("beispiele/fremd-ip/pruefung.py", vhdl_args,
              "PASS: vhdl 7 edges and 256 byte values; host model only")
        print("foreign-vhdl: host-pass; real checks not-run")
        child("beispiele/fremd-ip/pruefung.py", ["--route", "verilog"],
              "PASS: verilog 7 edges and 256 byte values; host model only")
        print("foreign-verilog: host-pass; real checks not-run")
        for x in range(256):
            observed = x ^ (0x0F if args.inject_fault == "wrong-function" else 0xFF)
            expected = 255 - x
            if observed != expected:
                raise ValueError(f"semantic-host: input {x:02X}: expected {expected:02X}, got {observed:02X}")
        print("semantic-host: host-pass; 256 bytes; real checks not-run")
        child("beispiele/netzlisten-ip/pruefung.py", [],
              "PASS: validated bindings and 256 input bytes; fictional host interpreter only")
        print("fictional-netlist: host-pass; real checks not-run")
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        print(f"FAIL: {exc}; host checks only")
        return 1
    print("PASS: 4 host profiles; real HDL, C# HDL, netlist, co-simulation and timing not-run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
