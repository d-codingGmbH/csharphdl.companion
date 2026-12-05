#!/usr/bin/env python3
"""EX-023 bounded host comparison; no HDL or C# HDL execution."""
import argparse

# Inputs and independent expected post-edge observations (q, y).
TRACE = (
    (1, 0x00, 0x00, 0x00),
    (0, 0x12, 0xED, 0x00),
    (0, 0x34, 0xCB, 0xED),
    (0, 0x00, 0xFF, 0xCB),
    (1, 0xFF, 0x00, 0x00),
    (0, 0xA5, 0x5A, 0x00),
    (0, 0xFF, 0x00, 0x5A),
)


def transition(q, y, reset, x, fault):
    if reset:
        return (q if fault == "reset" and q is not None else 0), 0
    new_q = x ^ 0xFF
    return new_q, (new_q if fault == "immediate" else q)


def reference(queue, reset, x):
    # A two-place shift-register oracle using arithmetic complement.
    if reset:
        return [0, 0]
    return [255 - x, queue[0]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-fault", choices=("immediate", "reset"))
    args = parser.parse_args()
    q = y = None  # Deliberately no power-on initial value; first edge resets.
    expected_queue = [None, None]
    for edge, (reset, x, eq, ey) in enumerate(TRACE):
        q, y = transition(q, y, reset, x, args.inject_fault)
        expected_queue = reference(expected_queue, reset, x)
        expected = (eq, ey)
        if tuple(expected_queue) != expected:
            print(f"FAIL: reference edge {edge}: table {expected}, got {tuple(expected_queue)}; host only")
            return 1
        if (q, y) != expected:
            print(f"FAIL: migration edge {edge}: expected {expected}, got {(q, y)}; host only")
            return 1
    print("PASS: 7 edges; source and migration host models match the table; host only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
