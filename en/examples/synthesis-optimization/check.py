#!/usr/bin/env python3
"""EX-071: compare binary models exhaustively on the host without invoking a synthesizer."""
from itertools import product


def source(q, h, d, reset, enable, mutated=False):
    y = q ^ (3 if mutated and h else 0)
    nq = 0 if reset else (d if enable else q)
    nh = 0 if reset else ((1 - h) if enable else h)
    return y, nq, nh


def optimized(q, d, reset, enable):
    return q, (0 if reset else (d if enable else q))


def check():
    count = 0
    mutant_witness = None
    for q, h, d, reset, enable in product(range(4), range(2), range(4), range(2), range(2)):
        y, nq, nh = source(q, h, d, reset, enable)
        oy, onq = optimized(q, d, reset, enable)
        assert (y, nq) == (oy, onq), (q, h, d, reset, enable)
        assert source(nq, nh, d, 0, 0)[0] == onq  # output after the edge settles
        bad_y, _, _ = source(q, h, d, reset, enable, mutated=True)
        if bad_y != oy and mutant_witness is None:
            mutant_witness = (q, h, d, reset, enable, bad_y, oy)
        count += 1
    # The separately stated three-edge example in the chapter.
    q, h = 2, 1
    for d, reset, enable, expected in ((1, 1, 1, (0, 0)), (3, 0, 1, (3, 1)), (1, 0, 0, (3, 1))):
        _, q, h = source(q, h, d, reset, enable)
        assert (q, h) == expected
    assert count == 128
    assert mutant_witness == (0, 1, 0, 0, 0, 3, 0), mutant_witness
    print(f'EX-071: {count} state/input combinations match before and after the edge')
    print('mutant witness: q=0 h=1 d=0 reset=0 enable=0: source y=3, candidate y=0')


if __name__ == '__main__':
    check()
