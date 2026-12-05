#!/usr/bin/env python3
"""Check a binary host reference for EX-006; this is not an HDL simulation."""

from itertools import product
import argparse


def reference(select, data, a, b, *, truncate_sum=False):
    """Return a mux result, one-hot decoder and five-bit ripple-carry sum."""
    if select == 0:
        y, onehot = data[0], 0b0001
    elif select == 1:
        y, onehot = data[1], 0b0010
    elif select == 2:
        y, onehot = data[2], 0b0100
    else:
        y, onehot = data[3], 0b1000
    carry = 0
    total = 0
    for bit in range(4):
        x, z = (a >> bit) & 1, (b >> bit) & 1
        result = x ^ z ^ carry
        carry = (x & z) | (x & carry) | (z & carry)
        total |= result << bit
    total |= carry << 4
    return y, onehot, total & 0xF if truncate_sum else total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", action="store_true", help="demonstrate a truncated carry")
    args = parser.parse_args()
    if args.inject_fault:
        _, _, actual = reference(0, (0, 0, 0, 0), 9, 7, truncate_sum=True)
        if actual != 16:
            print(f"FAIL: truncated sum produced {actual}, expected 16")
            return 1
        raise AssertionError("injected fault was not detected")
    data_cases = 0
    for data in product(range(16), repeat=4):
        for select in range(4):
            y, decoded, _ = reference(select, data, 0, 0)
            if y != data[select] or decoded != 1 << select:
                raise AssertionError((select, data, y, decoded))
            data_cases += 1
    sum_cases = 0
    for a, b in product(range(16), repeat=2):
        _, _, actual = reference(0, (0, 0, 0, 0), a, b)
        if actual != a + b:
            raise AssertionError((a, b, actual, a + b))
        sum_cases += 1
    print(f"PASS: {data_cases} mux/decoder and {sum_cases} adder cases; host reference only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
