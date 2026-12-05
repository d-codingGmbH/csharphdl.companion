#!/usr/bin/env python3
"""EX-072: finite contract comparison for a fictional specialization."""
from itertools import product


def original(a, enable):
    return (1 - a) if enable else 0


def specialized(a, enable):
    # Dropping the input is equivalent only under the explicitly assumed enable=1 contract.
    return 1 - a


def main():
    rows = [(a, e, original(a, e), specialized(a, e))
            for a, e in product((0, 1), repeat=2)]
    assert rows == [(0, 0, 0, 1), (0, 1, 1, 1), (1, 0, 0, 0), (1, 1, 0, 0)]
    assert all(old == new for a, e, old, new in rows if e == 1)
    assert [(a, e) for a, e, old, new in rows if old != new] == [(0, 0)]
    print('PASS: all 4 binary inputs; 2 assumed enable=1 cases agree.')
    print('PASS: without assumption a=0, enable=0 distinguishes output 0 from 1.')
    print('Host truth-table only; no HDL, synthesis or timing execution.')


if __name__ == '__main__':
    main()
