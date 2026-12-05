#!/usr/bin/env python3
"""Fictional MMIO-1 edge model. Fixed traces are separate JSON data."""
import json
from pathlib import Path

STATUS, INPUT, OUTPUT, EVENTS = (0x20000000, 0x20000004, 0x20000008, 0x2000000c)
MASKS = {1, 2, 4, 8, 3, 12, 15}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unsigned(value, limit):
    return type(value) is int and 0 <= value <= limit


def valid_request(req):
    require(type(req) is dict and set(req) == {'op', 'address', 'mask', 'data', 'rd'}, 'request fields')
    require(req['op'] in ('R', 'W') and type(req['op']) is str, 'operation')
    require(unsigned(req['address'], 0xffffffff) and req['address'] % 4 == 0, 'aligned bus base')
    require(type(req['mask']) is int and req['mask'] in MASKS, 'natural lane mask')
    require(unsigned(req['data'], 0xffffffff) and unsigned(req['rd'], 31), 'request values')


def kind(req):
    address, mask, op = req['address'], req['mask'], req['op']
    if address == STATUS and op == 'R' and mask == 15:
        return 'status'
    if address == INPUT and op == 'W' and mask in (1, 15):
        return 'input'
    if address == OUTPUT and op == 'R' and mask in (1, 15):
        return 'output'
    if address == EVENTS and op in ('R', 'W'):
        return 'event-read' if op == 'R' else 'event-write'
    return 'error'


def run(case, mutant=None):
    state = case['initial']
    require(type(state) is dict and set(state) == {'armed', 'full', 'data', 'event'}, 'initial state')
    require(all(type(state[k]) is bool for k in ('armed', 'full', 'event')), 'state flags')
    require((not state['full'] and state['data'] is None) or
            (state['full'] and unsigned(state['data'], 255)), 'buffer value')
    armed, full, data, sticky = state['armed'], state['full'], state['data'], state['event']
    counts = [0, 0, 0]  # accepted input, output, error
    rows = []
    waiting = None
    for edge in case['edges']:
        require(type(edge) is dict and set(edge) == {'reset', 'event_in', 'request'}, 'edge shape')
        require(type(edge['reset']) is bool and type(edge['event_in']) is bool, 'edge flags')
        reset, event_in, req = edge['reset'], edge['event_in'], edge['request']
        if req is not None:
            valid_request(req)
        if waiting is not None and not reset:
            require(req == waiting, 'master changed a stalled request')
        active = req is not None and (armed or mutant == 'repeat') and not reset
        typ = kind(req) if req is not None else None
        if mutant == 'skip_x0' and active and typ == 'output' and req['rd'] == 0:
            active = False
        out_ready = bool(active and typ == 'output')
        in_ready = not full or out_ready
        in_valid = bool(active and typ == 'input')
        if active:
            ready = (in_ready if typ == 'input' else full if typ == 'output' else True)
            error = bool(ready and typ == 'error')
        else:
            ready, error = False, False
        rdata = None
        if active and ready and not error:
            if typ == 'status':
                rdata = int(in_ready) | (int(full) << 1)
                if mutant == 'read_data_coupled' and req['data'] != 0:
                    rdata ^= 1
            elif typ == 'output':
                rdata = data
            elif typ == 'event-read':
                rdata = int(sticky or (event_in and mutant == 'read_after_event')) if req['mask'] & 1 else 0
        if mutant == 'ignore_backpressure' and active and typ == 'input':
            ready = True
        accepted = bool(active and ready)
        waiting = dict(req) if active and not ready else None
        # Include complete external pre-edge observations and post-edge state/effects.
        before = [armed, full, data, sticky, in_ready, out_ready, in_valid,
                  ready, error, rdata]
        cpu_write = None
        if reset:
            armed, full, data, sticky = False, (full if mutant == 'reset_does_not_clear' else False), (data if mutant == 'reset_does_not_clear' else None), False
        else:
            if req is None:
                armed = True
            elif accepted:
                armed = False
                if error:
                    counts[2] += 1
                elif typ == 'input':
                    counts[0] += 1
                    full = True
                    data = (req['data'] & 0xff) ^ (0 if mutant == 'no_complement' else 0xff)
                elif typ == 'output':
                    counts[1] += 1
                    if req['rd'] != 0:
                        # LB sign-extension is a core concern; this bus model returns lane bits.
                        cpu_write = rdata
                    full, data = False, None
                elif typ in ('status', 'event-read') and req['rd'] != 0:
                    cpu_write = rdata
                elif typ == 'event-write':
                    enabled = bool(req['mask'] & 1) if mutant != 'wrong_lane' else True
                    one = bool(req['data'] & 1) if mutant != 'missing_w1c' else True
                    if enabled and one:
                        sticky = False
            if event_in and not (mutant == 'clear_wins' and accepted and typ == 'event-write' and
                                 req['mask'] & 1 and req['data'] & 1):
                sticky = True
        rows.append({'before': before, 'accepted': accepted,
                     'after': [armed, full, data, sticky, *counts, cpu_write]})
    return rows


def main():
    cases = json.loads(Path(__file__).with_name('expected-traces.json').read_text(encoding='utf-8'))
    for name, case in cases.items():
        got = run(case)
        require(got == case['expected'], f'{name}: expected {case["expected"]}, got {got}')
    mutants = [
        ('repeat', 'errors', 1, 'accepted', None, True),
        ('read_data_coupled', 'read-ignores-write-data', 0, 'before', 9, 0),
        ('skip_x0', 'input-output', 7, 'accepted', None, False),
        ('read_after_event', 'events-read', 0, 'before', 9, 1),
        ('reset_does_not_clear', 'full-stall-reset', 1, 'after', 1, True),
        ('ignore_backpressure', 'full-stall-reset', 0, 'accepted', None, True),
        ('no_complement', 'input-output', 2, 'after', 2, 0x35),
        ('wrong_lane', 'events', 0, 'after', 3, False),
        ('clear_wins', 'events', 2, 'after', 3, False),
        ('missing_w1c', 'events', 8, 'after', 3, False),
    ]
    for fault, name, edge, group, pos, wrong in mutants:
        actual = run(cases[name], fault)
        observation = actual[edge][group] if pos is None else actual[edge][group][pos]
        require(observation == wrong and actual != cases[name]['expected'], f'undetected {fault}: {actual}')
    malformed = [
        {'op':'R', 'address':STATUS+1, 'mask':1, 'data':0, 'rd':0},
        {'op':'W', 'address':INPUT, 'mask':5, 'data':0, 'rd':0},
        {'op':'X', 'address':INPUT, 'mask':1, 'data':0, 'rd':0},
        {'op':'W', 'address':INPUT, 'mask':1, 'data':True, 'rd':0},
        {'op':'R', 'address':OUTPUT, 'mask':1, 'data':0, 'rd':32},
    ]
    for req in malformed:
        try:
            valid_request(req)
        except ValueError:
            continue
        raise ValueError(f'invalid input accepted: {req}')
    print(f'EX-126: {len(cases)} fixed traces, {len(mutants)} executed mutants, {len(malformed)} malformed inputs passed')


if __name__ == '__main__':
    main()
