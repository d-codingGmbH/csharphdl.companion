#!/usr/bin/env python3
"""EX-085 finite host check; does not execute SystemVerilog or pseudocode."""

# Hand-derived post-edge tables: (reset, x, expected q, expected y), hex bytes.
TRACES = (
    ((1, 0x00, 0x00, 0x00), (0, 0x12, 0xED, 0x00),
     (0, 0x34, 0xCB, 0xED), (0, 0x00, 0xFF, 0xCB),
     (1, 0xFF, 0x00, 0x00), (0, 0xA5, 0x5A, 0x00),
     (0, 0xFF, 0x00, 0x5A)),
    ((1, 0x12, 0x00, 0x00), (0, 0x00, 0xFF, 0x00),
     (1, 0x34, 0x00, 0x00), (0, 0x00, 0xFF, 0x00),
     (0, 0xFF, 0x00, 0xFF), (1, 0xFF, 0x00, 0x00),
     (1, 0x12, 0x00, 0x00), (0, 0xA5, 0x5A, 0x00)),
)


def oracle(trace):
    # Compute expected y from last data sampled since reset, not old q.
    previous_input = None
    observations = []
    for reset, x, _, _ in trace:
        if reset:
            previous_input = None
            observations.append((0, 0))
        else:
            expected_y = 0 if previous_input is None else 255 - previous_input
            observations.append((255 - x, expected_y))
            previous_input = x
    return observations


def candidate(trace, fault=None):
    q = y = None
    observations = []
    for reset, x, _, _ in trace:
        if reset:
            q = q if fault == 'miss_q_reset' and q is not None else 0
            y = 0
        else:
            old_q = q
            q = x ^ 0xFF
            y = q if fault == 'blocking' else old_q
        observations.append((q, y))
    return observations


def main():
    for trace in TRACES:
        expected = [(q, y) for _, _, q, y in trace]
        assert oracle(trace) == expected
        assert candidate(trace) == expected
    assert candidate(TRACES[0], 'blocking')[1] == (0xED, 0xED)
    assert candidate(TRACES[1], 'miss_q_reset')[2] == (0xFF, 0x00)
    assert candidate(TRACES[1], 'miss_q_reset')[3] == (0xFF, 0xFF)
    print('PASS: 15 hand-specified edges, two host traces, blocking and reset faults detected; no HDL executed')


if __name__ == '__main__':
    main()
