#!/usr/bin/env python3
"""Independent bounded reference for MMIO-1 EVENTS; no implementation imports."""
import json
from pathlib import Path

MASKS = {1, 2, 4, 8, 3, 12, 15}  # all naturally aligned SB, SH and SW lanes


def require(test, message):
    if not test:
        raise ValueError(message)


def uint(n, upper):
    return type(n) is int and 0 <= n <= upper


def run(case, mutant=None):
    require(type(case) is dict and set(case) <= {'initial', 'edges', 'rows'}, 'scenario fields')
    state = case.get('initial')
    require(type(state) is int and state in (0, 1), 'initial bit')
    require(type(case.get('edges')) is list, 'edges must be a list')
    armed, held, clears = True, None, 0
    rows = []
    for e in case['edges']:
        require(type(e) is dict and set(e) <= {'valid', 'ready', 'reset', 'event', 'error', 'op', 'mask', 'data'}, 'edge fields')
        require('valid' in e and 'ready' in e, 'valid and ready required')
        for key in ('valid', 'ready', 'reset', 'event', 'error'):
            require(type(e.get(key, False)) is bool, f'{key} must be bool')
        valid, ready, reset, event, error = (e.get(k, False) for k in ('valid', 'ready', 'reset', 'event', 'error'))
        op, mask, data = e.get('op', 'write'), e.get('mask', 0), e.get('data', 0)
        require(type(op) is str and op in ('read', 'write'), 'operation')
        require(uint(mask, 15) and uint(data, 0xffffffff), 'mask/data')
        payload = (op, mask, data)
        if held is not None and not reset:
            require(valid and payload == held, 'stalled request was not held stable')
        prior = state
        bus_ready = bool((ready or mutant == 'ignore_ready') and (armed or mutant == 'ignore_arm') and not reset)
        if reset:
            state, armed, held = 0, False, None
            if mutant == 'reset_loses' and event:
                state = 1
            rows.append([state, armed, False, False, None, clears, bus_ready])
            continue
        accepted = (valid or mutant == 'ignore_valid') and bus_ready
        failed = bool(accepted and (error or mask not in MASKS))
        read = None
        clear = False
        if accepted and op == 'read' and not failed:
            read = prior if mask & 1 else 0
            if mutant == 'read_after_set' and event and mask & 1:
                read = 1
        if accepted and op == 'write' and (not failed or mutant == 'clear_on_error'):
            clear = bool(mask & 1 and data & 1)
            if mutant == 'ignore_lane':
                clear = bool(data)
            if mutant == 'ignore_data':
                clear = bool(mask & 1)
            if clear:
                clears += 1
                state = (state ^ 1) if mutant == 'toggle_instead_of_clear' else 0
        if event and not (failed and mutant == 'suppress_event_on_error'):
            if not (clear and mutant == 'clear_wins'):
                state = 1
        if accepted:
            armed, held = False, None
        elif not valid:
            armed, held = True, None
        elif armed and not ready:
            held = payload
        rows.append([state, armed, bool(accepted), failed, read, clears, bus_ready])
    return rows


def main():
    cases = json.loads(Path(__file__).with_name('expected-traces.json').read_text(encoding='utf-8'))
    for name, case in cases.items():
        actual = run(case)
        require(actual == case['rows'], f'{name}: expected {case["rows"]}, got {actual}')
    # Fixed bad observations identify each executing mutation.
    mutants = [
        ('ignore_lane', 'sb_lane1', 0, 0, 0),
        ('ignore_data', 'lane0_zero', 0, 0, 0),
        ('clear_wins', 'set_wins', 0, 0, 0),
        ('reset_loses', 'reset_wins', 0, 0, 1),
        ('clear_on_error', 'error_independent_set', 0, 5, 1),
        ('suppress_event_on_error', 'error_independent_set', 0, 0, 0),
        ('ignore_ready', 'wait_repeat', 0, 2, True),
        ('ignore_arm', 'wait_repeat', 3, 2, True),
        ('ignore_valid', 'no_valid', 0, 0, 0),
        ('toggle_instead_of_clear', 'wait_repeat', 5, 0, 1),
        ('read_after_set', 'read_and_set', 0, 4, 1),
    ]
    for mutant, name, edge, field, wrong in mutants:
        actual = run(cases[name], mutant)
        require(actual[edge][field] == wrong and actual != cases[name]['rows'], f'mutant {mutant} not detected')
    invalid = [
        {'initial': True, 'edges': []},
        {'initial': 0, 'edges': [{'valid': 1, 'ready': True}]},
        {'initial': 0, 'edges': [{'valid': True, 'ready': True, 'mask': 16}]},
        {'initial': 0, 'edges': [{'valid': True, 'ready': True, 'mask': 1, 'data': -1}]},
        {'initial': 0, 'edges': [{'valid': True, 'ready': True, 'op': 'unsupported', 'mask': 1, 'data': 0}]},
        {'initial': 0, 'edges': [{'valid': True, 'ready': False, 'mask': 1, 'data': 1}, {'valid': True, 'ready': True, 'mask': 1, 'data': 0}]},
        {'initial': 0, 'edges': [{'valid': True, 'ready': False, 'mask': 1, 'data': 1}, {'valid': False, 'ready': True}]},
    ]
    for bad in invalid:
        try:
            run(bad)
        except ValueError:
            continue
        raise ValueError(f'invalid input accepted: {bad}')
    print(f'EX-127: {len(cases)} fixed traces, {len(mutants)} executed mutants, {len(invalid)} invalid inputs passed')


if __name__ == '__main__':
    main()
