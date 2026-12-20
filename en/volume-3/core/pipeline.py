#!/usr/bin/env python3
"""Replay EX-149 to EX-151 from supplied events, without evaluating operand values."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def fetch_probe(response, options):
    # EX-150 tracks one request, including the possibility of replacing B at the edge.
    slot, port, lost = [], [], []
    t = 4
    while True:
        free = t >= response if options["early"] else t > response
        busy = options["shared"] and t <= response
        if not free:
            slot.append(t)
        if busy:
            port.append(t)
        if free and not busy:
            return dict(slot=slot, port=port, blocked=lost, fetchN=t)
        lost.append(t)
        t += 1


def replay(instructions, case):
    # The window of the first three instructions ends at B.W, even with the N probe.
    # Only EX-151 extends it through the retirement of the branch target.
    load, add, branch, store, other, target = instructions
    if [row["op"] for row in instructions] != ["lw", "add", "beq", "sb", "addi", "addi"]:
        raise ValueError("This exercise expects the six instruction classes from EX-151")
    if len({r["name"] for r in instructions}) != 6:
        raise ValueError("Duplicate instruction identity")
    if any(type(case[f]) is not bool for f in ("forward", "taken")):
        raise ValueError("Branch outcome and forwarding choice must be known")
    valid, ready = case["response"], case["ready"]
    if any(type(t) is not int or t < 4 for t in (valid, ready)):
        raise ValueError("Supply the first valid and ready cycles, both at or after 4")
    # Both signals are held from the given cycle. No invented answer for an unknown time.
    response = max(valid, ready)
    probe = case.get("probe")
    if probe and not case["forward"]:
        raise ValueError("EX-150 assumes forwarding")
    result = fetch_probe(response, probe) if probe else {}
    available = {}
    commits = []
    x_slots = []
    first_x = 3  # F1, D2
    for row in (load, add, branch):
        x = first_x
        while any(available.get(src, 0) > x for src in row["src"]):
            x += 1
        x_slots.append(x)
        last_m = response if row is load else x + 1
        w = last_m + 1
        commits.append([row["name"], w])
        if row["dst"] not in (None, "x0"):
            # A bypass reaches X one cycle after production. A register read in W reaches X in W+1.
            produced = last_m if row is load else x
            available[row["dst"]] = (produced if case["forward"] else w) + 1
        first_x = max(x + 1, last_m)  # M must be able to take the next result
    if case["taken"]:
        result["flush"] = [store["name"]] if probe else [store["name"], other["name"]]
        result["fetchT"] = x_slots[-1] + 1
        if not probe:
            x_slots.append(result["fetchT"] + 2)
            commits.append([target["name"], x_slots[-1] + 2])
    result.update(retired=len(commits), cycles=commits[-1][1], commits=commits,
                  idleX=[t for t in range(3, x_slots[-1]) if t not in x_slots])
    return result


def verify(actual, expected):
    if actual != expected:
        raise ValueError(f"Trace mismatch: {actual} expected {expected}")
    if "blocked" in actual:
        if len(actual["blocked"]) != actual["fetchN"] - 4:
            raise ValueError("Inconsistent fetch delay")
        if sorted(set(actual["slot"]) | set(actual["port"])) != actual["blocked"]:
            raise ValueError("Unexplained fetch delay")


def double_count(result):
    return dict(result, blocked=sorted(result["slot"] + result["port"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="store_true", help="Include event sequences")
    args = parser.parse_args()
    inputs, expected = read("pipeline.json"), read("pipeline-expected.json")
    actual = {}
    for case in inputs["cases"]:
        key = case["name"]
        if key in actual:
            raise ValueError("Duplicate case")
        row = replay(inputs["instructions"], case)
        verify(row, expected[key])
        actual[key] = row
        print(key, row["retired"], "retired,", row["cycles"], "cycles,",
              len(row["idleX"]), "idle X,", len(row.get("blocked", [])) if "blocked" in row else "-",
              "blocked fetch")
        if args.trace:
            print(json.dumps(row))
    if actual.keys() != expected.keys():
        raise ValueError("Missing case")
    broken = double_count(actual["shared"])
    try:
        verify(broken, expected["shared"])
    except ValueError:
        print("PASS overlap control: rejected", len(broken["blocked"]), "instead of 3")
    else:
        raise ValueError("Accepted double counting")
    a, b = actual["registers"]["cycles"], actual["bypass"]["cycles"]
    print(f"EX-149 equal clock: time saved {(a-b)/a:.2%}, speedup {a/b:.3f}x")


if __name__ == "__main__":
    main()
