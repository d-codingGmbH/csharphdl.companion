#!/usr/bin/env python3
"""Trace a Python LP-01 buffer model; this does not execute C# HDL."""

import argparse
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Edge:
    reset: int
    in_valid: int
    in_data: int
    out_ready: int


@dataclass(frozen=True)
class Result:
    in_ready: int
    out_valid: int
    out_data: Optional[int]
    accept_in: int
    delivered: Optional[int]
    pending_after: int
    data_after: Optional[int]


STIMULUS = (
    Edge(1, 1, 0x80, 1), Edge(0, 1, 0x12, 0),
    Edge(0, 1, 0x34, 0), Edge(0, 1, 0x34, 0),
    Edge(0, 1, 0x34, 1), Edge(0, 0, 0x00, 1),
)

# Independently derived from LP-01's transaction contract, not from the model.
EXPECTED = (
    Result(1, 1, 0xA5, 0, None, 0, None),
    Result(1, 0, None, 1, None, 1, 0xED),
    Result(0, 1, 0xED, 0, None, 1, 0xED),
    Result(0, 1, 0xED, 0, None, 1, 0xED),
    Result(1, 1, 0xED, 1, 0xED, 1, 0xCB),
    Result(1, 1, 0xCB, 0, 0xCB, 0, None),
)


def show(value):
    return '--' if value is None else f'{value:02X}'


def model_edge(pending, data, edge, fault):
    in_ready = not pending or bool(edge.out_ready)
    out_data = data if pending else None
    accept = not edge.reset and bool(edge.in_valid) and in_ready
    deliver = not edge.reset and pending and bool(edge.out_ready)
    delivered = data if deliver else None
    if edge.reset:
        next_pending, next_data = False, data
    elif fault and pending and not edge.out_ready and edge.in_valid:
        next_pending, next_data = True, edge.in_data ^ 0xFF
    elif accept:
        next_pending, next_data = True, edge.in_data ^ 0xFF
    elif deliver:
        next_pending, next_data = False, data
    else:
        next_pending, next_data = pending, data
    result = Result(int(in_ready), int(pending), out_data, int(accept), delivered,
                    int(next_pending), next_data if next_pending else None)
    return next_pending, next_data, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inject-fault', action='store_true')
    args = parser.parse_args()
    pending, data = True, 0xA5  # Explicitly supplied; not a power-up guarantee.
    mismatches = []
    print('edge rst iv data or ir ov out in delivered after_valid after_data')
    for number, (edge, expected) in enumerate(zip(STIMULUS, EXPECTED)):
        pending, data, actual = model_edge(pending, data, edge, args.inject_fault)
        print(f'{number:>4} {edge.reset:>3} {edge.in_valid:>2} {edge.in_data:02X} '
              f'{edge.out_ready:>2} {actual.in_ready:>2} {actual.out_valid:>2} '
              f'{show(actual.out_data):>3} {actual.accept_in:>2} '
              f'{show(actual.delivered):>9} {actual.pending_after:>11} '
              f'{show(actual.data_after):>10}')
        if actual != expected:
            mismatches.append((number, expected, actual))
    if len(STIMULUS) != len(EXPECTED):
        print('FAIL: incomplete expected trace')
        return 1
    if mismatches:
        number, expected, actual = mismatches[0]
        print(f'FAIL: earliest difference edge {number}; expected={expected}; observed={actual}')
        return 1
    print('PASS: 6 expected edges; corrected Python host model only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
