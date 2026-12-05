#!/usr/bin/env python3
"""Coverage illustration over a Python host model, not C# HDL execution."""

import argparse
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Edge:
    reset: int
    in_valid: int
    in_data: int
    out_ready: int


STIMULUS = (
    Edge(1, 1, 0x80, 1),  # Abort the explicitly established old transaction.
    Edge(0, 1, 0x12, 0),  # Fill; independent expected result is ED.
    Edge(0, 1, 0x34, 0),  # Stall; 34 stays offered and stable.
    Edge(0, 1, 0x34, 0),  # Stall again.
    Edge(0, 1, 0x34, 1),  # Deliver ED and accept 34; expected CB.
    Edge(0, 0, 0x00, 1),  # Deliver CB.
    Edge(0, 0, 0x00, 0),  # Empty and idle.
)

BINS = ('reset', 'empty_idle', 'fill', 'stall', 'replace', 'drain')
EXPECTED_COUNTS = {'reset': 1, 'empty_idle': 1, 'fill': 1,
                   'stall': 2, 'replace': 1, 'drain': 1}
# Hand-derived externally, indexed by edge; None means the output is invalid.
EXPECTED_AFTER = (None, 0xED, 0xED, 0xED, 0xCB, None, None)


def classify(pending, edge):
    """Exactly one bin for these chosen edge combinations; not full coverage."""
    if edge.reset:
        return 'reset'
    if not pending:
        return 'fill' if edge.in_valid else 'empty_idle'
    if not edge.out_ready:
        return 'stall'
    return 'replace' if edge.in_valid else 'drain'


def model_edge(pending, data, edge, fault):
    """Separate conceptual buffer model with injectable illustrative defects."""
    if edge.reset:
        return False, data
    ready = not pending or bool(edge.out_ready)
    if fault == 'stall' and pending and not edge.out_ready and edge.in_valid:
        return True, edge.in_data ^ 0xFF  # Invalid overwrite under stall.
    if edge.in_valid and ready:
        return True, edge.in_data if fault == 'data' else edge.in_data ^ 0xFF
    if pending and edge.out_ready:
        return False, data
    return pending, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--inject-fault', choices=('stall', 'data'))
    modes.add_argument('--demonstrate-gap', action='store_true')
    args = parser.parse_args()
    fault = 'data' if args.demonstrate_gap else args.inject_fault
    pending, data = True, 0xA5  # Explicit test setup, not a power-up claim.
    bins = Counter()
    triggers = Counter()
    first_data_error = None
    for i, edge in enumerate(STIMULUS):
        old_pending, old_data = pending, data
        bins[classify(old_pending, edge)] += 1
        pending, data = model_edge(old_pending, old_data, edge, fault)
        if edge.reset:
            triggers['reset'] += 1
            if pending:
                print(f'FAIL: edge {i}: reset did not clear pending')
                return 1
        elif old_pending and not edge.out_ready:
            triggers['stall'] += 1
            if not pending or data != old_data:
                print(f'FAIL: edge {i}: stall expected valid/{old_data:02X}, '
                      f'observed {int(pending)}/{data:02X}')
                return 1
        expected = EXPECTED_AFTER[i]
        observed = data if pending else None
        if observed != expected and first_data_error is None:
            first_data_error = (i, expected, observed)
    if dict(bins) != EXPECTED_COUNTS or dict(triggers) != {'reset': 1, 'stall': 2}:
        print(f'FAIL: unexpected bins={dict(bins)}, triggers={dict(triggers)}')
        return 1
    coverage = sum(bins[b] > 0 for b in BINS)
    if args.demonstrate_gap:
        if first_data_error != (1, 0xED, 0x12):
            print(f'FAIL: expected illustrative oracle mismatch, got {first_data_error}')
            return 1
        print('GAP: 6/6 bins, 3/3 property checks; edge 1 data expected ED, observed 12; host model only')
        return 0
    if first_data_error is not None:
        i, expected, observed = first_data_error
        show = lambda value: 'invalid' if value is None else f'{value:02X}'
        print(f'FAIL: edge {i}: expected data {show(expected)}, observed {show(observed)}')
        return 1
    print('PASS: 6/6 bins; reset=1 empty_idle=1 fill=1 stall=2 replace=1 drain=1; '
          '3/3 property checks; host model only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
