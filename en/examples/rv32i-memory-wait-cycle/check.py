#!/usr/bin/env python3
"""Bounded edge model; the independently written JSON is the test oracle."""
import json
from pathlib import Path

RAM = 0x10000000
MASK32 = 0xffffffff
WIDTH = {"LB": 1, "LBU": 1, "LH": 2, "LHU": 2, "LW": 4,
         "SB": 1, "SH": 2, "SW": 4}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unsigned(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def prepare(request):
    require(type(request) is dict and set(request) == {"op", "address", "value", "rd"}, "request fields")
    op, address, value, rd = (request[k] for k in ("op", "address", "value", "rd"))
    require(type(op) is str and op in WIDTH, "unsupported operation")
    require(unsigned(address, MASK32) and unsigned(value, MASK32) and unsigned(rd, 31), "request operand")
    width = WIDTH[op]
    if address % width:
        return None, "alignment"
    rom = 0 <= address and address + width - 1 <= 0xffff
    ram = RAM <= address and address + width - 1 <= RAM + 0xffff
    if not (ram or (rom and op.startswith("L"))):
        return None, "access"
    # The bus protocol test models one RAM word, not the whole allowed address map.
    require((address & ~3) == RAM, "outside bounded host sample")
    lane = address & 3
    return {"op": op, "address": address & ~3, "mask": ((1 << width) - 1) << lane,
            "data": ((value & ((1 << (8 * width)) - 1)) << (8 * lane)) if op.startswith("S") else 0,
            "lane": lane, "width": width, "rd": rd}, None


def run(case, mutant=None):
    pending, fault = prepare(case["request"])
    require(fault is None, "scenario must pass preflight")
    require(unsigned(case.get("initial_word", 0x12345678), MASK32), "initial word")
    word = case.get("initial_word", 0x12345678)
    effects = 0
    rows = []
    saved = dict(pending)
    for index, edge in enumerate(case["edges"]):
        require(type(edge) is dict and set(edge) <= {"ready", "reset", "error"} and "ready" in edge, "edge fields")
        require(all(type(x) is bool for x in edge.values()), "edge flags")
        reset, ready, error = (edge.get(k, False) for k in ("reset", "ready", "error"))
        # Reset takes precedence and withdraws an unaccepted request before sampling.
        if reset and mutant != "reset_accepts":
            pending = None
        if mutant == "repeat" and pending is None and not reset and index > 0:
            pending = dict(saved)
        visible = dict(pending) if pending is not None else None
        if mutant == "unstable" and visible and index == 1 and not ready:
            visible["data"] ^= 1
        if mutant == "lane" and visible and visible["op"] == "SB":
            visible["mask"] = 1
        if mutant == "skip_x0" and visible and visible["op"].startswith("L") and visible["rd"] == 0:
            visible = None
            pending = None
        accepted = visible is not None and ready
        trap = None
        write = None
        if mutant == "premature" and visible is not None and not ready:
            effects += 1
        if accepted:
            if error and mutant != "ignore_error":
                trap = "access"
            else:
                effects += 1
                if visible["op"].startswith("S"):
                    for lane in range(4):
                        if visible["mask"] & (1 << lane):
                            bits = 0xff << (8 * lane)
                            word = (word & ~bits) | (visible["data"] & bits)
                else:
                    bits = visible["width"] * 8
                    raw = (word >> (visible["lane"] * 8)) & ((1 << bits) - 1)
                    if visible["op"] in ("LB", "LH") and raw & (1 << (bits - 1)) and mutant != "zero_extend":
                        raw |= MASK32 ^ ((1 << bits) - 1)
                    if visible["rd"] != 0:
                        write = raw
            pending = None
        rows.append({"valid": visible is not None,
                     "op": visible["op"] if visible else None,
                     "address": visible["address"] if visible else None,
                     "mask": visible["mask"] if visible else None,
                     "data": visible["data"] if visible else None,
                     "accepted": accepted, "trap": trap, "effects": effects,
                     "word": word, "pending": pending is not None, "write": write})
    return rows


def main():
    cases = json.loads(Path(__file__).with_name("expected-traces.json").read_text(encoding="utf-8"))
    for name, case in cases.items():
        got = run(case)
        require(got == case["rows"], f"{name}: expected {case['rows']}, got {got}")
    # (mutant, case, edge index, observable, independently predicted bad value)
    mutations = [
        ("unstable", "wait_store", 1, "data", 2864434396),
        ("premature", "wait_store", 0, "effects", 1),
        ("ignore_error", "error_store", 1, "word", 2864434397),
        ("reset_accepts", "reset_wait", 1, "accepted", True),
        ("lane", "byte_store", 0, "mask", 1),
        ("skip_x0", "x0_load", 0, "valid", False),
        ("zero_extend", "signed_load", 0, "write", 128),
    ]
    for mutant, name, index, field, expected_bad in mutations:
        actual = run(cases[name], mutant)
        require(actual[index][field] == expected_bad, f"mutant {mutant}: unexpected observation")
        require(actual != cases[name]["rows"], f"mutant {mutant} survived")
    # After successful acceptance, ready remaining high must not reaccept.
    repeated = dict(cases["byte_store"])
    repeated["edges"] = [{"ready": True}, {"ready": True}]
    correct, broken = run(repeated), run(repeated, "repeat")
    require(correct[1]["accepted"] is False and broken[1]["accepted"] is True and broken[1]["effects"] == 2,
            "repeat acceptance mutant")
    invalid = [
        ({"op": "LW", "address": RAM + 1, "value": 0, "rd": 1}, "alignment"),
        ({"op": "SH", "address": RAM + 0xffff, "value": 0, "rd": 0}, "alignment"),
        ({"op": "LW", "address": RAM + 0x10000, "value": 0, "rd": 1}, "access"),
        ({"op": "SW", "address": 0, "value": 0, "rd": 0}, "access"),
    ]
    for request, reason in invalid:
        payload, fault = prepare(request)
        require(payload is None and fault == reason, f"preflight {request}")
    malformed = [
        {"op": "NO", "address": RAM, "value": 0, "rd": 0},
        {"op": "LW", "address": -1, "value": 0, "rd": 0},
        {"op": "LW", "address": 1 << 32, "value": 0, "rd": 0},
        {"op": "LW", "address": RAM, "value": 0, "rd": 32},
        {"op": "LW", "address": RAM, "value": True, "rd": 0},
        {"op": "LW", "address": RAM, "value": 0},
    ]
    for request in malformed:
        try:
            prepare(request)
        except ValueError:
            continue
        raise ValueError(f"malformed request accepted: {request}")
    print(f"{len(cases)} fixed traces, {len(mutations) + 1} executed mutants, "
          f"{len(invalid)} preflight traps, {len(malformed)} malformed requests: passed")


if __name__ == "__main__":
    main()
