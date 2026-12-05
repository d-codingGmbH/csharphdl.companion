#!/usr/bin/env python3
"""EX-060: test mathematical oracles and a weak metamorphic relation."""


def specification(x):
    return 255 - x


def candidate(x):
    return x ^ 0xFF


def wrong_identity(x):
    return x


def main():
    for x in range(256):
        assert candidate(x) == specification(x)
        assert candidate(candidate(x)) == x
        assert wrong_identity(wrong_identity(x)) == x
    mismatches = [x for x in range(256) if wrong_identity(x) != specification(x)]
    assert len(mismatches) == 256
    assert (candidate(0x12), specification(0x12), wrong_identity(0x12)) == (0xED, 0xED, 0x12)
    print('PASS: 256 inversion values, exact integer oracle and involution.')
    print('PASS: faulty identity satisfies involution but mismatches all 256 exact expectations.')
    print('Python host calculations only; no C# HDL or hardware run.')


if __name__ == '__main__':
    main()
