#!/usr/bin/env python3
"""EX-086 binary teaching interpreter; no HDL, real cells, or timing run."""
import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).parent
EXPECTED = {(0, 0): 0, (0, 1): 0, (1, 0): 1, (1, 1): 0}

def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))

def check(net, lib):
    if net['format'] != 'EX086-fictional-v1' or net['top'] != 'filter_bit':
        raise ValueError('unknown teaching format or top')
    if net['ports'] != {'a': 'input', 'b': 'input', 'y': 'output'}:
        raise ValueError('top interface mismatch')
    if lib['name'] != 'EX086_FUNCTIONAL_FICTIONAL' or len(net['instances']) != 1:
        raise ValueError('library or instance count mismatch')
    inst = net['instances'][0]
    if inst['name'] != 'gate0' or inst['cell'] not in lib['cells']:
        raise ValueError('missing cell binding')
    cell = lib['cells'][inst['cell']]
    if cell['pins'] != {'A': 'input', 'B': 'input', 'Y': 'output'}:
        raise ValueError('cell pin contract mismatch')
    pins = inst['pins']
    if set(pins) != {'A', 'B', 'Y'} or pins['A'] not in ('a', 'b') or pins['B'] not in ('a', 'b') or pins['Y'] != 'y':
        raise ValueError('unsupported pin wiring')
    if cell['function'] == 'blackbox':
        raise ValueError('blackbox has no functional model')
    if cell['function'] != 'A_AND_NOT_B':
        raise ValueError('unknown functional model')
    for (a, b), expected in EXPECTED.items():
        wires = {'a': a, 'b': b}
        actual = wires[pins['A']] & (1 - wires[pins['B']])
        if actual != expected:
            raise ValueError(f'a={a}, b={b}: expected {expected}, got {actual}')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inject-fault', choices=('missing-cell', 'pin-swap', 'blackbox'))
    args = parser.parse_args()
    net, lib = copy.deepcopy(load('netzliste.json')), load('bibliothek.json')
    if args.inject_fault == 'missing-cell': net['instances'][0]['cell'] = 'UNKNOWN_T'
    if args.inject_fault == 'pin-swap':
        pins = net['instances'][0]['pins']
        pins['A'], pins['B'] = pins['B'], pins['A']
    if args.inject_fault == 'blackbox': net['instances'][0]['cell'] = 'MACRO_BB'
    try:
        check(net, lib)
    except (KeyError, TypeError, ValueError) as error:
        print(f'FAIL: {error}; fictional host check only')
        return 1
    print('PASS: 4 binary input rows; fictional binding and functional model only')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
