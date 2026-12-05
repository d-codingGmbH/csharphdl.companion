#!/usr/bin/env python3
"""EX-110: host-only 9-valued resolution and explicitly selected conversions."""
from itertools import product
from pathlib import Path

if not __debug__:
    raise SystemExit('Run without Python optimization (-O or -OO): checks require assertions.')

VALUES = 'UX01ZWLH-'


def pair(a, b):
    """Independent decision rules for two contributions, not table lookup."""
    if a not in VALUES or b not in VALUES or len(a) != 1 or len(b) != 1:
        raise ValueError('invalid nine-valued contribution')
    if 'U' in (a, b):
        return 'U'
    if a in 'X-' or b in 'X-':
        return 'X'
    strong = {a, b} & {'0', '1'}
    if len(strong) == 2:
        return 'X'
    if strong:
        return strong.pop()
    weak = {a, b} & {'W', 'L', 'H'}
    if 'W' in weak or len(weak) > 1:
        return 'W'
    if weak:
        return weak.pop()
    return 'Z'


def resolve(values):
    if any(type(value) is not str or len(value) != 1 or value not in VALUES for value in values):
        raise ValueError('invalid nine-valued contribution')
    if len(values) == 1:
        return values[0]
    result = 'Z'
    for value in values:
        result = pair(result, value)
    return result


def load_oracle():
    rows = [line.split() for line in (Path(__file__).parent / 'expected-values.txt').read_text(encoding='utf-8').splitlines()
            if line.strip() and not line.lstrip().startswith('#')]
    assert len(rows) == 9 and all(len(row) == 10 for row in rows)
    assert ''.join(row[0] for row in rows) == VALUES
    assert all(value in VALUES and len(value) == 1 for row in rows for value in row[1:])
    return {row[0]: dict(zip(VALUES, row[1:])) for row in rows}


def table_resolve(values, table):
    if len(values) == 1:
        return values[0]
    result = 'Z'
    for value in values:
        result = table[result][value]
    return result


def to_four(value):
    if value in ('U', 'X', 'W', '-'):
        return 'X'
    if value in ('0', 'L'):
        return '0'
    if value in ('1', 'H'):
        return '1'
    if value == 'Z':
        return 'Z'
    raise ValueError('invalid nine-valued contribution')


def to_binary(value):
    if value in ('0', '1'):
        return int(value)
    if value in ('X', 'Z'):
        raise ValueError('binary conversion rejects unknown and high impedance')
    raise ValueError('invalid four-valued input')


def logical_and_example(a, b):
    """Only the two documented operator facts, not a full AND implementation."""
    examples = {('U', '0'): '0', ('Z', '1'): 'X'}
    return examples[(a, b)]


def mutated_pair(name, a, b):
    """Execute a deliberate misconception before falling back to correct rules."""
    if name == 'U-as-X' and 'U' in (a, b):
        return 'X'
    if name == 'weak-over-strong' and 'H' in (a, b) and '0' in (a, b):
        return 'H'
    if name == 'weak-conflict-as-X' and {a, b} == {'L', 'H'}:
        return 'X'
    if name == 'dash-as-wildcard' and '-' in (a, b):
        return b if a == '-' else a
    return pair(a, b)


def missing_single_driver_special_case(drivers):
    result = 'Z'
    for value in drivers:
        result = pair(result, value)
    return result


def silently_convert_unknown_to_zero(value):
    """Faulty conversion that maps every non-one value to zero."""
    return int(value == '1')


def main():
    table = load_oracle()
    for a, b in product(VALUES, repeat=2):
        assert pair(a, b) == table[a][b], (a, b, pair(a, b), table[a][b])
    checked = 0
    for length in range(5):
        for drivers in product(VALUES, repeat=length):
            assert resolve(drivers) == table_resolve(drivers, table), drivers
            checked += 1
    assert checked == 7381
    assert resolve(()) == 'Z'
    assert all(resolve((v,)) == v for v in VALUES)
    assert resolve(('-',)) == '-' and resolve(('Z', '-')) == 'X'
    assert resolve(('U', 'X', '-')) == 'U'
    assert resolve(('0', '1', 'Z')) == 'X'
    assert resolve(('H', 'L', 'Z')) == 'W'
    assert resolve(('H', '0', 'Z')) == '0'
    assert logical_and_example('U', '0') == '0' and resolve(('U', '0')) == 'U'
    assert logical_and_example('Z', '1') == 'X' and resolve(('Z', '1')) == '1'
    expected_four = 'XX01ZX01X'  # U X 0 1 Z W L H -
    assert ''.join(to_four(v) for v in VALUES) == expected_four
    assert to_binary('0') == 0 and to_binary('1') == 1
    for value in ('X', 'Z'):
        try:
            to_binary(value)
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid conversion accepted {value}')
    for value in ('?', '', '00'):
        try:
            resolve((value,))
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid driver accepted {value!r}')
    # Execute specific faulty strategies; each has an independently pinned
    # expected and wrong result. '-' is a literal value, not a wildcard.
    mutations = {
        'single-driver-fold': (missing_single_driver_special_case(('-',)), resolve(('-',)), 'X'),
        'U-as-X': (mutated_pair('U-as-X', 'U', '0'), resolve(('U', '0')), 'X'),
        'weak-over-strong': (mutated_pair('weak-over-strong', '0', 'H'), resolve(('0', 'H')), 'H'),
        'weak-conflict-as-X': (mutated_pair('weak-conflict-as-X', 'L', 'H'), resolve(('L', 'H')), 'X'),
        'dash-as-wildcard': (mutated_pair('dash-as-wildcard', '-', '0'), resolve(('-', '0')), '0'),
        'silent-X-as-zero': (silently_convert_unknown_to_zero(to_four('U')), 'reject', 0),
        'operator-as-resolution': (resolve(('U', '0')), logical_and_example('U', '0'), 'U'),
    }
    for name, (observed_wrong, expected, pinned_wrong) in mutations.items():
        assert observed_wrong == pinned_wrong and observed_wrong != expected, name
    print(f'PASS: 81 literal pair results; {checked} driver sequences of length 0..4')
    print('PASS: 9 single-driver values, operator contrasts, all conversions and 7 targeted mutations')
    print('Host-only checks: no VHDL, C# HDL, EDA, timing or hardware execution.')


if __name__ == '__main__':
    main()
