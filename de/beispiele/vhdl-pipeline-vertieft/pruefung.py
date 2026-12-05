#!/usr/bin/env python3
"""Finite host model check for EX-081; runs no HDL or pseudocode."""
from itertools import product

# Independent oracle: records samples since the most recent reset, not q.
# It also predicts q to identify both state components after each edge.
def oracle(trace):
    samples = []
    result = []
    for reset, value in trace:
        if reset:
            samples.clear()
            result.append((0, 0))
        else:
            previous_y = 255 - samples[-1] if samples else 0
            samples.append(value)
            result.append((255 - value, previous_y))
    return result


def transition(trace, faulty=False):
    # All inputs used here begin with reset; no power-on value is assumed.
    q = y = None
    result = []
    for reset, value in trace:
        if reset:
            q = y = 0
        else:
            old_q = q
            q = value ^ 0xFF
            y = q if faulty else old_q
        result.append((q, y))
    return result


def main():
    example = [(1, 0x00), (0, 0x12), (0, 0x34), (0, 0x00),
               (1, 0xFF), (0, 0xA5), (0, 0xFF)]
    expected = [(0x00, 0x00), (0xED, 0x00), (0xCB, 0xED),
                (0xFF, 0xCB), (0x00, 0x00), (0x5A, 0x00), (0x00, 0x5A)]
    assert oracle(example) == expected
    assert transition(example) == expected
    faulty = transition(example, faulty=True)
    assert faulty[1] == (0xED, 0xED) and faulty[1] != expected[1]
    options = list(product((0, 1), (0x00, 0x12, 0xFF)))
    count = 0
    for suffix in product(options, repeat=4):
        trace = [(1, 0)] + list(suffix)
        assert transition(trace) == oracle(trace), trace
        count += 1
    print(f"PASS: supplied 7-edge trace, immediate-update fault detected at edge 1; {count} bounded host traces; no HDL executed")


if __name__ == '__main__':
    main()
