#!/usr/bin/env python3
"""EX-024 bounded host comparison; does not run SystemVerilog or C# HDL."""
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


def candidate(q, y, reset, x, fault):
    if reset:
        return (q if fault == "reset" and q is not None else 0), 0
    next_q = x ^ 0xFF
    return next_q, (next_q if fault == "immediate" else q)


def reference(stages, reset, x):
    # Separate shift-register formulation using the arithmetic complement.
    if reset:
        return [0, 0]
    return [255 - x, stages[0]]


def sign_extend_8_to_16(value, fault):
    if fault == "signedness":
        return value  # faulty zero extension
    return value | (0xFF00 if value & 0x80 else 0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inject-fault", choices=("immediate", "reset", "signedness"))
    args = parser.parse_args()
    q = y = None  # First observed edge applies reset; no startup value assumed.
    stages = [None, None]
    for edge, (reset, x, eq, ey) in enumerate(TRACE):
        q, y = candidate(q, y, reset, x, args.inject_fault)
        stages = reference(stages, reset, x)
        expected = (eq, ey)
        if tuple(stages) != expected:
            print(f"FAIL: oracle edge {edge}: table {expected}, got {tuple(stages)}; host only")
            return 1
        if (q, y) != expected:
            print(f"FAIL: pipeline edge {edge}: expected {expected}, got {(q, y)}; host only")
            return 1
    # An independent arithmetic interpretation of signed two's complement.
    for value in range(256):
        expected = (value if value < 128 else value - 256) % 65536
        observed = sign_extend_8_to_16(value, args.inject_fault)
        if observed != expected:
            print(f"FAIL: sign extension byte {value:02X}: expected {expected:04X}, got {observed:04X}; host only")
            return 1
    print("PASS: 7 pipeline edges and 256 signed-extension values; host only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
