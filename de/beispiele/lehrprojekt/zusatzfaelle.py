#!/usr/bin/env python3
"""Three directed transaction traces for the existing LP-01 host model only."""

import argparse
from pruefung import candidate


# (input valid, input data, output ready, accepted, delivered or None,
#  expected next pending, expected next data); reset is 0 throughout.
# Each case explicitly starts empty with retained data 00. Expected values are
# fixed from the contract, independently of the implementation under test.
CASES = (
    ('separate-values', (
        (1, 0x00, 0, 1, None, 1, 0xFF),
        (0, 0x00, 1, 0, 0xFF, 0, 0xFF),
        (1, 0xFF, 0, 1, None, 1, 0x00),
        (0, 0x00, 1, 0, 0x00, 0, 0x00),
        (1, 0x12, 0, 1, None, 1, 0xED),
        (0, 0x00, 1, 0, 0xED, 0, 0xED),
    )),
    ('continuous-replace', (
        (1, 0x10, 1, 1, None, 1, 0xEF),
        (1, 0x20, 1, 1, 0xEF, 1, 0xDF),
        (1, 0x30, 1, 1, 0xDF, 1, 0xCF),
        (1, 0x40, 1, 1, 0xCF, 1, 0xBF),
        (0, 0x00, 1, 0, 0xBF, 0, 0xBF),
    )),
    ('single-stall', (
        (1, 0xA5, 1, 1, None, 1, 0x5A),
        (1, 0x34, 0, 0, None, 1, 0x5A),
        (1, 0x34, 1, 1, 0x5A, 1, 0xCB),
        (0, 0x00, 1, 0, 0xCB, 0, 0xCB),
    )),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inject-fault', action='store_true')
    args = parser.parse_args()
    edges = 0
    for name, rows in CASES:
        pending, data = 0, 0
        for edge, (valid, word, ready, accept, delivered, next_pending, next_data) in enumerate(rows):
            actual = candidate(pending, data, 0, valid, word, ready, fault=args.inject_fault)
            _, _, out_data, actual_in, actual_out, pending, data = actual
            observed = (int(actual_in), out_data if actual_out else None, int(pending), data)
            expected = (accept, delivered, next_pending, next_data)
            if observed != expected:
                print(f'FAIL: {name} edge {edge}: expected={expected}; observed={observed}')
                return 1
            edges += 1
    print(f'PASS: {len(CASES)} directed traces, {edges} edges; LP-01 host model only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
