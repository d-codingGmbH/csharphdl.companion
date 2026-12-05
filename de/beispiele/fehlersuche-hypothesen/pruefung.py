#!/usr/bin/env python3
"""EX-063: deterministic finite Python host experiments, not HDL simulation."""
import argparse
import json
from pathlib import Path

PROFILE = 'ex063-v1'
CASES = [
    {'name': 'phase', 'pending': 0, 'data': 0, 'reset': 0, 'valid': 1, 'input': 0x12, 'ready': 1, 'fault': 'none'},
    {'name': 'data', 'pending': 0, 'data': 0, 'reset': 0, 'valid': 1, 'input': 0x12, 'ready': 1, 'fault': 'bit0'},
    {'name': 'reset-monitor', 'pending': 1, 'data': 0xED, 'reset': 1, 'valid': 1, 'input': 0x34, 'ready': 1, 'fault': 'monitor'},
]


def run_case(case):
    pending, data = case['pending'], case['data']
    reset, valid, word, ready = case['reset'], case['valid'], case['input'], case['ready']
    # Snapshot BEFORE the functional edge; invalid data is never compared.
    out_valid, out_data = pending, data
    in_ready = int(not pending or ready)
    in_transfer = int(not reset and valid and in_ready)
    out_transfer = int(not reset and out_valid and ready)
    # Purposely broken monitor for one scenario: omits reset from the predicates.
    observed_in = int(valid and in_ready) if case['fault'] == 'monitor' else in_transfer
    observed_out = int(out_valid and ready) if case['fault'] == 'monitor' else out_transfer
    # Host candidate: functional next state only, not a simulator scheduling model.
    if reset:
        next_pending, next_data = 0, data
    elif in_transfer:
        next_pending = 1
        next_data = word ^ (0xFE if case['fault'] == 'bit0' else 0xFF)
    elif out_transfer:
        next_pending, next_data = 0, data
    else:
        next_pending, next_data = pending, data
    return {'pre_valid': out_valid, 'pre_data': out_data,
            'in_transfer': in_transfer, 'out_transfer': out_transfer,
            'monitor_in': observed_in, 'monitor_out': observed_out,
            'post_valid': next_pending, 'post_data': next_data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--record', type=Path)
    group.add_argument('--replay', type=Path)
    args = parser.parse_args()
    if args.replay:
        record = json.loads(args.replay.read_text(encoding='utf-8'))
        if json.dumps(record, sort_keys=True) != json.dumps({'profile': PROFILE, 'cases': CASES}, sort_keys=True):
            parser.error('record differs from the defined experiments')
    elif args.record:
        args.record.write_text(json.dumps({'profile': PROFILE, 'cases': CASES}, indent=2) + '\n', encoding='utf-8')
    phase, data, reset = (run_case(case) for case in CASES)
    # Hard-coded, independently derived results; not computed from run_case.
    assert phase == {'pre_valid': 0, 'pre_data': 0, 'in_transfer': 1, 'out_transfer': 0,
                     'monitor_in': 1, 'monitor_out': 0, 'post_valid': 1, 'post_data': 0xED}
    assert data == {'pre_valid': 0, 'pre_data': 0, 'in_transfer': 1, 'out_transfer': 0,
                    'monitor_in': 1, 'monitor_out': 0, 'post_valid': 1, 'post_data': 0xEC}
    assert reset == {'pre_valid': 1, 'pre_data': 0xED, 'in_transfer': 0, 'out_transfer': 0,
                     'monitor_in': 1, 'monitor_out': 1, 'post_valid': 0, 'post_data': 0xED}
    print('phase: early=invalid stable=ED expected=ED diagnosis=early-observation')
    print('data: early=invalid stable=EC expected=ED diagnosis=data-bit0')
    print('reset-monitor: expected-transfers=0/0 monitor=1/1 diagnosis=reset-not-qualified')
    print('PASS: EX-063 three finite Python host experiments; no HDL execution')


if __name__ == '__main__':
    main()
