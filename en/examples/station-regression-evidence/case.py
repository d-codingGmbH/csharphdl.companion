#!/usr/bin/env python3
"""EX-067: six deterministic binary LP-01 host cases, not HDL."""
import argparse

# Each trace is a named sequence with explicit initial (pending, data) and rows:
# inputs (reset, valid, word, ready), then hand-derived expected projection
# (input transfer, output transfer, delivered word or None, next valid, next valid data or None).
CASES = {
 'LP-T01': [
   ('values', (0, 0), [((0,1,0x00,1),(1,0,None,1,0xFF)), ((0,0,0,1),(0,1,0xFF,0,None)),
                         ((0,1,0xFF,1),(1,0,None,1,0x00)), ((0,0,0,1),(0,1,0x00,0,None)),
                         ((0,1,0x12,1),(1,0,None,1,0xED)), ((0,0,0,1),(0,1,0xED,0,None))])],
 'LP-T02': [
   ('stall', (1, 0xED), [((0,1,0x34,0),(0,0,None,1,0xED)), ((0,1,0x34,0),(0,0,None,1,0xED)),
                          ((0,1,0x34,1),(1,1,0xED,1,0xCB)), ((0,0,0,1),(0,1,0xCB,0,None))])],
 'LP-T03': [
   ('exchange', (1, 0xED), [((0,1,0x34,1),(1,1,0xED,1,0xCB)), ((0,0,0,1),(0,1,0xCB,0,None))])],
 'LP-T04': [
   ('reset', (1, 0xED), [((1,1,0x34,1),(0,0,None,0,None))])],
 'LP-T05': [
   ('throughput', (0, 0), [((0,1,0x10,1),(1,0,None,1,0xEF)), ((0,1,0x20,1),(1,1,0xEF,1,0xDF)),
                             ((0,1,0x30,1),(1,1,0xDF,1,0xCF)), ((0,1,0x40,1),(1,1,0xCF,1,0xBF)),
                             ((0,0,0,1),(0,1,0xBF,0,None))])],
 'LP-T06': [
   ('zero-stall-reset', (1,0xED), [((1,0,0,1),(0,0,None,0,None))]),
   ('one-stall-reset', (1,0xED), [((0,0,0,0),(0,0,None,1,0xED)), ((1,0,0,1),(0,0,None,0,None))]),
   ('two-stall-reset', (1,0xED), [((0,0,0,0),(0,0,None,1,0xED)), ((0,0,0,0),(0,0,None,1,0xED)),
                                    ((1,0,0,1),(0,0,None,0,None))])],
}
FIELDS = ('in', 'out', 'delivered', 'next-valid', 'next-data')


def step(pending, data, inputs, fault):
    reset, valid, word, ready = inputs
    in_ready = (not pending) or ready
    if fault == 'no-exchange-ready' and pending:
        in_ready = False
    accept_in = bool(valid and in_ready and (not reset or fault == 'reset-transfers'))
    accept_out = bool(pending and ready and (not reset or fault == 'reset-transfers'))
    delivered = data if accept_out else None
    if reset:
        next_pending, next_data = (pending if fault == 'reset-hold' else 0), data
    elif fault == 'stall-overwrite' and pending and not ready and valid:
        next_pending, next_data = 1, word ^ 0xFF
    elif fault == 'drop-exchange' and accept_in and accept_out:
        next_pending, next_data = 0, data
    elif accept_in:
        next_pending = 1
        next_data = word if fault == 'no-invert' else word ^ 0xFF
    elif accept_out:
        next_pending, next_data = 0, data
    else:
        next_pending, next_data = pending, data
    return (int(accept_in), int(accept_out), delivered, int(next_pending), next_data if next_pending else None), (int(next_pending), next_data)


FAULTS = {'LP-T01': 'no-invert', 'LP-T02': 'stall-overwrite', 'LP-T03': 'drop-exchange',
          'LP-T04': 'reset-transfers', 'LP-T05': 'no-exchange-ready', 'LP-T06': 'reset-hold'}


def format_value(value):
    return '-' if value is None else str(value)


def run(case, inject):
    for trace, initial, rows in CASES[case]:
        state = initial
        for edge, (inputs, expected) in enumerate(rows):
            actual, state = step(*state, inputs, FAULTS[case] if inject else 'none')
            for field, got, want in zip(FIELDS, actual, expected):
                if got != want:
                    print(f'FAIL case={case} trace={trace} edge={edge} field={field} expected={format_value(want)} actual={format_value(got)}')
                    return 1
    print(f'PASS case={case} traces={len(CASES[case])} host-only')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True, choices=CASES)
    parser.add_argument('--fault', action='store_true')
    args = parser.parse_args()
    return run(args.case, args.fault)


if __name__ == '__main__':
    raise SystemExit(main())
