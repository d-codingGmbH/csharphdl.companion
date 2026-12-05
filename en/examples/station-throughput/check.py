#!/usr/bin/env python3
"""LP-01 throughput exercise: reference trace, with no HDL execution."""


def main():
    # Each row gives a visible offer (or None), receiver ready, and pre-edge pending.
    stimuli = [(0x10, 1), (0x20, 1), (0x30, 0), (0x30, 0), (0x30, 1),
               (0x40, 1), (0x50, 0), (0x50, 1), (None, 1), (None, 1)]
    expected = [
        (1, 0, None, 0xEF), (1, 1, 0xEF, 0xDF),
        (0, 0, None, 0xDF), (0, 0, None, 0xDF),
        (1, 1, 0xDF, 0xCF), (1, 1, 0xCF, 0xBF),
        (0, 0, None, 0xBF), (1, 1, 0xBF, 0xAF),
        (0, 1, 0xAF, None), (0, 0, None, None),
    ]
    waiting = None
    observed = []
    for offer, ready in stimuli:
        # Reference queue has capacity one. Transfers observe the pre-edge queue.
        outgoing = waiting if waiting is not None and ready else None
        input_fire = offer is not None and (waiting is None or bool(ready))
        if outgoing is not None:
            waiting = None
        if input_fire:
            assert waiting is None
            waiting = 255 - offer
        observed.append((int(input_fire), int(outgoing is not None), outgoing, waiting))
    assert observed == expected
    assert [row[2] for row in observed if row[1]] == [0xEF, 0xDF, 0xCF, 0xBF, 0xAF]
    assert sum(row[0] for row in observed) == sum(row[1] for row in observed) == 5
    assert sum(row[1] for row in observed[:9]) == 5
    print('PASS: ten edges, five accepted inputs, five ordered outputs, explicit 9-edge window.')
    print('Queue host model only; no HDL simulation, timing, or physical run.')


if __name__ == '__main__':
    main()
