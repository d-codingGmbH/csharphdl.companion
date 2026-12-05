#!/usr/bin/env python3
"""EX-075: check a fictional FPGA profile and an explicit expected trace on the host."""
import copy
import json
from pathlib import Path

PROFILE = json.loads((Path(__file__).parent / 'profile.json').read_text())
PORTS = {'clk':'in', 'reset':'in', 'in_valid':'in', 'in_ready':'out',
         'out_valid':'out', 'out_ready':'in'}
PORTS.update({f'in_data[{i}]':'in' for i in range(8)})
PORTS.update({f'out_data[{i}]':'out' for i in range(8)})
PINS = {signal: f'P{i:02d}' for i, signal in enumerate(PORTS, 1)}


def validate(p):
    entries = p['ports']
    signals = [item['signal'] for item in entries]
    pins = [item['pin'] for item in entries]
    if len(signals) != len(PORTS) or set(signals) != set(PORTS):
        raise ValueError('port set mismatch')
    if len(pins) != len(set(pins)):
        raise ValueError('duplicate pin')
    if set(pins) != {f'P{i:02d}' for i in range(1,23)}:
        raise ValueError('unexpected teaching pin')
    if any(item['pin'] != PINS[item['signal']] for item in entries):
        raise ValueError('pin mapping mismatch')
    if any(item['direction'] != PORTS[item['signal']] for item in entries):
        raise ValueError('direction mismatch')
    if p['voltage_v'] != 3.3 or any(item['voltage_v'] != p['voltage_v'] for item in entries):
        raise ValueError('voltage mismatch')
    if p['clock_mhz'] * p['clock_period_ns'] != 1000:
        raise ValueError('clock mismatch')
    if not (p['input_min_ns'] <= p['input_max_ns'] and p['output_min_ns'] <= p['output_max_ns']):
        raise ValueError('invalid delay interval')
    if p['reset'] != 'synchronous active high':
        raise ValueError('reset mismatch')


def edge(pending, data, reset, valid, offered, ready_out):
    ready_in = not pending or ready_out
    take_in = not reset and valid and ready_in
    take_out = not reset and pending and ready_out
    observed = data if take_out else None
    if reset:
        next_pending, next_data = False, data
    elif take_in:
        next_pending, next_data = True, offered ^ 0xff
    elif take_out:
        next_pending, next_data = False, data
    else:
        next_pending, next_data = pending, data
    return ready_in, take_in, take_out, observed, next_pending, next_data


def must_reject(p, reason):
    try:
        validate(p)
    except ValueError as err:
        assert str(err) == reason, (err, reason)
    else:
        raise AssertionError(f'expected {reason}')


def main():
    validate(PROFILE)
    mutations = []
    p = copy.deepcopy(PROFILE); p['ports'][1]['pin'] = p['ports'][0]['pin']; mutations.append((p, 'duplicate pin'))
    p = copy.deepcopy(PROFILE); p['ports'][0]['pin'], p['ports'][1]['pin'] = p['ports'][1]['pin'], p['ports'][0]['pin']; mutations.append((p, 'pin mapping mismatch'))
    p = copy.deepcopy(PROFILE); p['ports'][3]['direction'] = 'in'; mutations.append((p, 'direction mismatch'))
    p = copy.deepcopy(PROFILE); p['ports'][4]['voltage_v'] = 1.8; mutations.append((p, 'voltage mismatch'))
    p = copy.deepcopy(PROFILE); p['clock_period_ns'] = 12.0; mutations.append((p, 'clock mismatch'))
    p = copy.deepcopy(PROFILE); p['input_min_ns'] = 3.0; mutations.append((p, 'invalid delay interval'))
    p = copy.deepcopy(PROFILE); p['ports'].pop(); mutations.append((p, 'port set mismatch'))
    for p, reason in mutations:
        must_reject(p, reason)
    # Begin after a coordinated reset with an empty buffer. Data when empty is ignored.
    pending, data = False, 0
    rows = [
        (0,1,0x12,0,(True, True, False, None, True, 0xed)),
        (0,1,0x34,0,(False,False,False,None,True,0xed)),
        (0,1,0x34,1,(True,True,True,0xed,True,0xcb)),
        (1,0,0,1,(True,False,False,None,False,0xcb)),
        (0,1,0xab,0,(True,True,False,None,True,0x54)),
        (0,0,0,1,(True,False,True,0x54,False,0x54)),
    ]
    for reset,valid,offered,ready_out,expected in rows:
        result = edge(pending,data,reset,valid,offered,ready_out)
        assert result == expected, (result, expected)
        pending,data = result[-2:]
    print('PASS: 22-port teaching profile, 7 specifically identified negative cases, 6 expected edges')
    print('Host-only: no FPGA tool, electrical test, bitstream or board execution')


if __name__ == '__main__':
    main()
