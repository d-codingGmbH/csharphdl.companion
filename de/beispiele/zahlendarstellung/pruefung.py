#!/usr/bin/env python3
"""EX-033: host check of an 8-bit teaching model; not a product execution."""
from itertools import product


def model(a, b):
    # Boolean carry propagation; bit 8 carries out of the eighth full-adder.
    carry = 0
    result = 0
    for bit in range(8):
        x, y = (a >> bit) & 1, (b >> bit) & 1
        digit = x ^ y ^ carry
        carry = (x & y) | (x & carry) | (y & carry)
        result |= digit << bit
    sign_a, sign_b, sign_r = (a >> 7) & 1, (b >> 7) & 1, (result >> 7) & 1
    overflow = int(sign_a == sign_b and sign_r != sign_a)
    return result, carry, overflow


def signed(x):
    return x if x < 128 else x - 256


def main():
    # Independently specified cases: result bits, unsigned carry, signed overflow.
    cases = [
        (0x7F, 0x01, 0x80, 0, 1),
        (0xFF, 0x01, 0x00, 1, 0),
        (0x80, 0xFF, 0x7F, 1, 1),
        (0xF0, 0x0F, 0xFF, 0, 0),
        (0x55, 0x33, 0x88, 0, 1),
        (0x80, 0x80, 0x00, 1, 1),
    ]
    for a, b, r, c, v in cases:
        actual = model(a, b)
        if actual != (r, c, v):
            raise AssertionError((a, b, (r, c, v), actual))
    for a, b in product(range(256), repeat=2):
        total = a + b
        signed_total = signed(a) + signed(b)
        expected = total % 256, int(total >= 256), int(not -128 <= signed_total <= 127)
        actual = model(a, b)
        if actual != expected:
            raise AssertionError((a, b, expected, actual))
    print('PASS: 6 specified cases and 65,536 pairs of the separate Python host model; no C# HDL run.')


if __name__ == '__main__':
    main()
