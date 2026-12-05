#!/usr/bin/env python3
"""EX-113: independent rule-model against fixed reference data, host only."""
from __future__ import annotations
import json
from pathlib import Path
import sys

SYMBOLS = 'UX01ZWLH-'


class StructureError(ValueError):
    """Multiple sources on an unresolved scalar under this contract."""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pair(a, b, fault=None):
    require(type(a) is str and len(a) == 1 and a in SYMBOLS, 'invalid first value')
    require(type(b) is str and len(b) == 1 and b in SYMBOLS, 'invalid second value')
    values = {a, b}
    if 'U' in values:
        return 'U'
    if 'X' in values or '-' in values:
        return 'X'
    if a == 'Z':
        return b
    if b == 'Z':
        return a
    if '0' in values and '1' in values:
        return '1' if fault == 'strong-conflict' else 'X'
    if '0' in values:
        return '0'
    if '1' in values:
        return '1'
    if 'W' in values:
        return 'W'
    if a == b:
        return a
    return '0' if fault == 'weak-conflict' else 'W'


def value(drivers, kind='resolved', profile='IEEE_1164_REFERENCE', fault=None):
    require(profile == 'IEEE_1164_REFERENCE', 'unsupported value profile')
    require(kind in ('resolved', 'unresolved'), 'invalid signal kind')
    require(type(drivers) is list, 'drivers must be a list')
    require(all(type(d) is str and len(d) == 1 and d in SYMBOLS for d in drivers), 'invalid driver value')
    if kind == 'unresolved':
        if fault == 'count-only-active':
            count = sum(d != 'Z' for d in drivers)
        else:
            count = len(drivers)
        if count > 1:
            raise StructureError('unresolved scalar has multiple sources')
        return drivers[0] if drivers else None
    if not drivers:
        return '0' if fault == 'empty-zero' else 'Z'
    if len(drivers) == 1 and fault != 'fold-single':
        return drivers[0]
    result = 'Z'
    for d in drivers:
        result = pair(result, d, fault)
    return result


def nine_to_four(v, fault=None):
    require(type(v) is str and len(v) == 1 and v in SYMBOLS, 'invalid nine-state value')
    mapping = {'U': 'X', 'X': 'X', '0': '0', '1': '1', 'Z': 'Z',
               'W': 'X', 'L': '0', 'H': '1', '-': 'X'}
    result = mapping[v]
    if fault == 'lose-z' and v == 'Z':
        result = 'X'
    symbol_changed = result != v
    return result, symbol_changed


def four_to_two(v, fault=None):
    require(type(v) is str and len(v) == 1 and v in '01XZ', 'invalid four-state value')
    if v in 'XZ':
        if fault == 'replace-unknown':
            return '0'
        raise ValueError('no two-state value for X or Z')
    return v


def expect(actual, expected, case):
    if actual != expected:
        raise RuntimeError(f'{case}: expected {expected!r}, got {actual!r}')


def expect_error(error, fn, *args, case):
    try:
        fn(*args)
    except error:
        return
    except Exception as exc:
        raise RuntimeError(f'{case}: wrong error type {type(exc).__name__}') from exc
    raise RuntimeError(f'{case}: expected {error.__name__}, no error')


def run():
    data = json.loads((Path(__file__).parent / 'expected-values.json').read_text(encoding='utf-8'))
    expect(data['symbols'], SYMBOLS, 'oracle symbol order')
    require(len(data['pair_rows']) == 9 and all(len(row) == 9 for row in data['pair_rows']), 'invalid oracle shape')
    for i, a in enumerate(SYMBOLS):
        for j, b in enumerate(SYMBOLS):
            expect(value([a, b]), data['pair_rows'][i][j], f'pair {a},{b}')
    for row in data['examples']:
        expect(value(row['drivers']), row['expected'], row['id'])
    for row in data['unresolved_cases']:
        if row.get('error'):
            expect_error(StructureError, value, row['drivers'], 'unresolved', case=row['id'])
        else:
            expect(value(row['drivers'], 'unresolved'), row['expected'], row['id'])
    for symbol, expected in data['nine_to_four'].items():
        expect(nine_to_four(symbol), (expected['value'], expected['symbol_changed']), f'convert {symbol}')
    for symbol, expected in data['four_to_two'].items():
        if expected is None:
            expect_error(ValueError, four_to_two, symbol, case=f'reject {symbol}')
        else:
            expect(four_to_two(symbol), expected, f'convert {symbol}')
    invalid = [([], 'unknown', 'IEEE_1164_REFERENCE'), ([], 'resolved', 'unknown'),
               (['A'], 'resolved', 'IEEE_1164_REFERENCE'), ([''], 'resolved', 'IEEE_1164_REFERENCE'),
               ([None], 'resolved', 'IEEE_1164_REFERENCE'), ('Z', 'resolved', 'IEEE_1164_REFERENCE')]
    for args in invalid:
        expect_error(ValueError, value, *args, case=f'invalid {args!r}')
    for bad in ('A', '', None, '01'):
        expect_error(ValueError, nine_to_four, bad, case=f'invalid nine {bad!r}')
        expect_error(ValueError, four_to_two, bad, case=f'invalid four {bad!r}')
    mutations = [
        ('empty-zero', [], 'Z'),
        ('fold-single', ['-'], '-'),
        ('strong-conflict', ['H', '0', '1'], 'X'),
        ('weak-conflict', ['H', 'Z', 'L'], 'W'),
    ]
    for fault, drivers, expected in mutations:
        observed = value(drivers, fault=fault)
        expect(observed, data['mutation_outputs'][fault], f'mutation {fault}')
        if observed == expected:
            raise RuntimeError(f'mutation not detected: {fault}')
    try:
        observed = value(['H', 'Z'], 'unresolved', fault='count-only-active')
        expect(observed, data['mutation_outputs']['count-only-active'], 'mutation count-only-active')
    except StructureError as exc:
        raise RuntimeError('mutation not activated: count-only-active') from exc
    observed = nine_to_four('Z', fault='lose-z')
    expect(observed, tuple(data['mutation_outputs']['lose-z']), 'mutation lose-z')
    if observed == ('Z', False):
        raise RuntimeError('mutation not detected: lose-z')
    observed = four_to_two('X', fault='replace-unknown')
    expect(observed, data['mutation_outputs']['replace-unknown'], 'mutation replace-unknown')
    expect_error(ValueError, four_to_two, 'X', case='baseline must reject X')
    print('PASS: 81 IEEE pair values, 7 fixed cases, 6 unresolved source cases')
    print('PASS: 9 conversions, 4 boundary values, 14 invalid inputs, 7 executed mutations')
    print('Host model and fixed expectations only; no HDL simulator or C# HDL implementation executed.')


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'FAIL: {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
