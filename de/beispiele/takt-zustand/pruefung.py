#!/usr/bin/env python3
"""EX-036: verify a separate binary Python host model, not the pseudocode."""
from itertools import product


def model(q, a, b, reset, enable):
    if reset:
        return 0, 0, 0
    if not enable:
        return q, a, b
    next_q = 0 if q == 5 else q + 1
    return next_q, b, a


def main():
    table = (1, 2, 3, 4, 5, 0)
    for q, a, b, reset, enable in product(range(6), (0, 1), (0, 1), (0, 1), (0, 1)):
        expected = (0, 0, 0) if reset else (table[q], b, a) if enable else (q, a, b)
        actual = model(q, a, b, reset, enable)
        if actual != expected:
            raise AssertionError((q, a, b, reset, enable, expected, actual))
    trace = [
        (0, 1, (5, 1, 0)), (0, 1, (0, 0, 1)),
        (0, 0, (0, 0, 1)), (0, 1, (1, 1, 0)),
        (1, 1, (0, 0, 0)), (0, 1, (1, 0, 0)),
    ]
    state = (4, 0, 1)
    for reset, enable, expected in trace:
        state = model(*state, reset, enable)
        if state != expected:
            raise AssertionError((reset, enable, expected, state))
    print('PASS: 96 host cases and 6 trace edges; no C# HDL execution or hardware timing.')


if __name__ == '__main__':
    main()
