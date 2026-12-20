#!/usr/bin/env python3
"""EX-152 to EX-154. Count edges on a supplied execution path, without an SDK.

The trace supplies branch outcomes and successful memory transfers. This model
answers timing questions only. It never interprets the program's data values.
"""
import argparse
import json
from pathlib import Path

# Extra edges for decode and for the pause after a data transfer, respectively.
OVERHEAD = {"LP-02": (1, 1), "LP-02-A": (0, 1), "LP-02-B": (1, 0), "LP-02-C": (0, 0)}


def acceptance(request, rule):
    """Fixed waits start with the request. A periodic grant has its own origin."""
    if "waits" in rule:
        if rule["waits"] < 0:
            raise ValueError("Negative wait count")
        return request + rule["waits"]
    first, period = rule["first"], rule["period"]
    if min(first, period) < 1:
        raise ValueError("Grant edges and period must be positive")
    return first if request <= first else request + (first - request) % period


def replay(path, variant, store_pc, rule):
    decode, pause = OVERHEAD[variant]
    events = []
    edge, pc = 1, 0
    for i, step in enumerate(path):
        if int(step["pc"], 16) != pc:
            raise ValueError(f"Unexpected path, expected PC {pc:02X}")
        events.append([edge, "fetch", pc])
        edge += 1 + decode  # execute edge
        op = step["op"]
        if op == "EBREAK":
            if i != len(path) - 1 or step["trap"] != "breakpoint":
                raise ValueError("Expected the first breakpoint at the end of the trace")
            events.append([edge, "trap", pc])
            return events
        if op in ("LBU", "LW", "SB"):
            request = edge + 1
            accepted = acceptance(request, rule) if pc == store_pc else request
            for wait in range(request, accepted):
                events.append([wait, "wait", pc])
            events.append([accepted, "transfer", pc])
            edge = accepted + pause
        elif op not in ("LUI", "ADDI", "ANDI", "JAL", "BEQ"):
            raise ValueError(f"Unsupported operation {op}")
        edge += 1
        events.append([edge, "retire", pc])
        edge += 1
        taken = op in ("BEQ", "JAL") and step["taken"]
        pc = int(step["target"], 16) if taken else pc + 4
    raise ValueError("Missing breakpoint")


def measure(events, store_pc):
    # The window ends at JAL retirement. Retain the later trap as a separate check.
    requests = [t for t, kind, pc in events if pc == store_pc and kind in ("wait", "transfer")]
    accepted, = [t for t, kind, pc in events if pc == store_pc and kind == "transfer"]
    store, = [t for t, kind, pc in events if pc == store_pc and kind == "retire"]
    jal, = [t for t, kind, pc in events if pc == 0x28 and kind == "retire"]
    trap, = [t for t, kind, pc in events if kind == "trap"]
    if events[0] != [1, "fetch", 0] or events[-1] != [trap, "trap", 0x30]:
        raise ValueError("Unexpected trace boundaries")
    if requests != list(range(requests[0], accepted + 1)) or not accepted < store < jal < trap:
        raise ValueError("Incorrect store or retirement order")
    return dict(firstRequest=requests[0], accepted=accepted, waits=len(requests) - 1,
                storeRetired=store, retiredJal=jal, firstTrap=trap)


def check(data, policy, variant):
    store_pc = int(data["storePC"], 16)
    events = replay(data["path"], variant, store_pc, data["rules"][policy])
    result = measure(events, store_pc)
    expected = data["expected"][policy][variant]
    if list(result) != data["fields"] or list(result.values()) != expected:
        raise ValueError(f"{policy}/{variant}: expected {expected}, computed {result}")
    return result, events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", choices=OVERHEAD, help="Show each event for this design")
    args = parser.parse_args()
    data = json.loads(Path(__file__).with_suffix(".json").read_bytes())
    print("policy design", *data["fields"])
    for policy, cases in data["expected"].items():
        for variant in cases:
            if args.trace and variant != args.trace:
                continue
            result, events = check(data, policy, variant)
            print(policy, variant, *result.values())
            if args.trace:
                print("  edge event    PC (hex)")
                for edge, kind, pc in events:
                    print(f"  {edge:4} {kind:8} {pc:02X}")


if __name__ == "__main__":
    main()
