#!/usr/bin/env python3
"""Interpret the restricted EX-025 JSON teaching netlist; no EDA tools."""
import argparse
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
MAX_BYTES = 65536


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"non-JSON numeric constant {value}")


def load(name):
    data = (BASE / name).read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"{name} exceeds {MAX_BYTES} bytes")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant)


def keys(obj, expected, context):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError(f"{context}: invalid object properties")


def validate(net, lib, profile):
    keys(profile, ("profile", "top", "library", "width", "bit_order"), "profile")
    if profile != {"profile": "EX-025 binary teaching profile", "top": "xor8_net",
                   "library": "EX025_FICTIONAL", "width": 8, "bit_order": "lsb0"}:
        raise ValueError("profile: unsupported configuration")
    keys(lib, ("library", "cells"), "library")
    if lib["library"] != profile["library"] or not isinstance(lib["cells"], dict):
        raise ValueError("library identity or cell table mismatch")
    keys(net, ("top", "inputs", "outputs", "instances"), "netlist")
    if net["top"] != profile["top"]:
        raise ValueError("top binding mismatch")
    inputs = [f"x{i}" for i in range(8)]
    outputs = [f"y{i}" for i in range(8)]
    if net["inputs"] != inputs or net["outputs"] != outputs:
        raise ValueError("port contract or bit order mismatch")
    if not isinstance(net["instances"], list):
        raise ValueError("instances must be an array")
    names, drivers = set(), set()
    for inst in net["instances"]:
        keys(inst, ("name", "cell", "pins"), "instance")
        if not isinstance(inst["name"], str) or not inst["name"] or inst["name"] in names:
            raise ValueError("invalid or duplicate instance name")
        names.add(inst["name"])
        cell_name = inst["cell"]
        if not isinstance(cell_name, str) or cell_name not in lib["cells"]:
            raise ValueError(f"missing cell binding {cell_name}")
        cell = lib["cells"][cell_name]
        keys(cell, ("pins", "function"), "cell")
        if cell != {"pins": {"I": "input", "Y": "output"}, "function": "NOT"}:
            raise ValueError("unsupported cell interface or function")
        keys(inst["pins"], ("I", "Y"), "instance pins")
        inp, out = inst["pins"]["I"], inst["pins"]["Y"]
        if inp not in inputs or out not in outputs:
            raise ValueError("pin binding outside port contract")
        if out in drivers:
            raise ValueError(f"multiple drivers for {out}")
        drivers.add(out)
    if drivers != set(outputs):
        raise ValueError("undriven output: " + ", ".join(sorted(set(outputs) - drivers)))
    if len(net["instances"]) != 8:
        raise ValueError("expected exactly eight inverter instances")


def evaluate(net, x):
    inputs = {f"x{i}": (x >> i) & 1 for i in range(8)}
    outputs = {}
    # validate() has already restricted every cell to binary NOT and direct ports.
    for inst in net["instances"]:
        outputs[inst["pins"]["Y"]] = 1 - inputs[inst["pins"]["I"]]
    return sum(outputs[f"y{i}"] << i for i in range(8))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-fault", choices=("missing-cell", "wrong-wire", "missing-driver"))
    args = parser.parse_args()
    try:
        net = load("netzliste.json")
        lib = load("bibliothek.json")
        profile = load("profil.json")
        # Faults alter in-memory copies only and never touch the source files.
        if args.inject_fault == "missing-cell":
            lib["cells"].pop("INV_T1")
        elif args.inject_fault == "wrong-wire":
            net["instances"][0]["pins"]["I"] = "x1"
        elif args.inject_fault == "missing-driver":
            net["instances"].pop(0)
        validate(net, lib, profile)
        for x in range(256):
            actual, expected = evaluate(net, x), 255 - x
            if actual != expected:
                print(f"FAIL: input {x:02X}, expected {expected:02X}, got {actual:02X}; host interpreter only")
                return 1
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, IndexError, RecursionError) as error:
        print(f"FAIL: invalid teaching model: {error}; host interpreter only")
        return 1
    print("PASS: validated bindings and 256 input bytes; fictional host interpreter only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
