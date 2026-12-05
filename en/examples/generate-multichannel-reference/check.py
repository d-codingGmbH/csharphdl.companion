#!/usr/bin/env python3
"""EX-112: bounded host models and independently written topology fixtures."""
import copy
import json
from pathlib import Path

if not __debug__:
    raise SystemExit('Run without Python optimization (-O or -OO): checks require assertions.')


def validate_configuration(groups, branch):
    if type(groups) is not int or groups not in (0, 1, 2):
        raise ValueError('G must be an integer in 0..2')
    if type(branch) is not str or branch not in ('COPY', 'INVERT'):
        raise ValueError('branch must be COPY or INVERT')


def topology(groups, branch, fault=None):
    """Create an illustrative symbolic topology, optionally with an injected fault."""
    validate_configuration(groups, branch)
    result = {'groups': [], 'lanes': [], 'zero_slots': list(range(2 * groups, 4))}
    for group in range(groups):
        result['groups'].append(f'g[{group}]')
        for lane in range(2):
            slot = 2 * group + lane
            result['lanes'].append({'path': f'g[{group}]/lane[{lane}]', 'branch': branch,
                                    'slot': slot, 'bits': [slot * 8, slot * 8 + 7]})
    if fault == 'omitted':
        result['lanes'].pop()
    elif fault == 'duplicated':
        result['lanes'].append(copy.deepcopy(result['lanes'][0]))
    elif fault == 'wrong-connection':
        result['lanes'][0]['slot'] = 1
        result['lanes'][0]['bits'] = [8, 15]
    elif fault == 'wrong-branch':
        result['lanes'][0]['branch'] = 'INVERT' if branch == 'COPY' else 'COPY'
    return result


class Bank:
    """State represented per lane; initial values denote an already reset state."""
    def __init__(self, structure, fault=None):
        self.structure = structure
        self.q = [0] * len(structure['lanes'])
        self.fault = fault

    def step(self, data, enable, reset=False):
        if (type(data) is not list or len(data) != 4
                or any(type(x) is not int or not 0 <= x <= 255 for x in data)
                or type(enable) is not int or not 0 <= enable <= 15 or type(reset) is not bool):
            raise ValueError('expected four bytes, four enable bits and Boolean reset')
        next_values = self.q[:]
        for k, lane in enumerate(self.structure['lanes']):
            slot = lane['slot']
            if reset:
                next_values[k] = 0
            elif enable & (1 << slot):
                next_values[k] = data[slot] ^ (255 if lane['branch'] == 'INVERT' else 0)
        if self.fault == 'merged-state' and len(next_values) > 1:
            next_values = [next_values[-1]] * len(next_values)
        self.q = next_values
        result = 0
        for value, lane in zip(self.q, self.structure['lanes']):
            result |= value << (8 * lane['slot'])
        return result


def packed_oracle(previous, groups, branch, data, enable, reset):
    """Separate arithmetic reference over a single packed integer, no lane list."""
    result = 0
    for slot in range(4):
        if slot >= groups * 2 or reset:
            byte = 0
        elif (enable // (2 ** slot)) % 2:
            byte = data[slot] if branch == 'COPY' else 255 - data[slot]
        else:
            byte = (previous // (256 ** slot)) % 256
        result += byte * (256 ** slot)
    return result


def trace(bank, steps):
    return [f'{bank.step(data, enable, reset):08X}' for data, enable, reset in steps]


def same_evidence(report_configuration, configuration):
    """A teaching receipt binds both structural count and branch."""
    return report_configuration == configuration


def main():
    fixtures = json.loads((Path(__file__).parent / 'expected-values.json').read_text(encoding='utf-8'))
    expected_keys = {'0:COPY', '0:INVERT', '1:COPY', '1:INVERT', '2:COPY', '2:INVERT'}
    assert set(fixtures['topologies']) == expected_keys and set(fixtures['traces']) == expected_keys
    first = [1, 3, 0xAA, 0xBB]
    second = [2, 9, 0x55, 0x66]
    steps = [([0, 0, 0, 0], 15, True), (first, 15, False), (second, 1, False)]
    sequences = 0
    for groups in range(3):
        for branch in ('COPY', 'INVERT'):
            key = f'{groups}:{branch}'
            built = topology(groups, branch)
            assert built == fixtures['topologies'][key], key
            assert trace(Bank(built), steps) == fixtures['traces'][key]
            for enable in range(16):
                for data in ([0, 1, 128, 255], first):
                    bank = Bank(built)
                    expected = 0
                    inputs = [([0, 0, 0, 0], 15, True), (data, enable, False),
                              (second, 15 ^ enable, False), ([9, 8, 7, 6], 0, False),
                              (first, 15, True)]
                    for values, mask, reset in inputs:
                        expected = packed_oracle(expected, groups, branch, values, mask, reset)
                        assert bank.step(values, mask, reset) == expected, (groups, branch, mask, reset)
                    assert expected == 0
                    sequences += 1
    assert fixtures['traces']['1:COPY'][1] == '00000301'
    assert fixtures['traces']['2:COPY'][1:] == ['BBAA0301', 'BBAA0302']
    assert fixtures['traces']['2:INVERT'][1] == '4455FCFE'
    for branch in ('COPY', 'INVERT'):
        old, new = topology(1, branch), topology(2, branch)
        assert old['lanes'] == new['lanes'][:2]
        assert old['groups'] == new['groups'][:1]
        assert not same_evidence((1, branch), (2, branch))
        assert same_evidence((1, branch), (1, branch))
    for groups, branch in [(-1, 'COPY'), (3, 'COPY'), (True, 'COPY'), (1.0, 'COPY'),
                           (None, 'COPY'), (1, 'copy'), (1, ''), (1, None), (1, True)]:
        try:
            topology(groups, branch)
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid configuration accepted: {groups!r}, {branch!r}')
    # Each mutation constructs and checks a wrong candidate; no expected result
    # is synthesized from the candidate. Structural defects fail the literal graph.
    fixture = fixtures['topologies']['2:COPY']
    for name in ('omitted', 'duplicated', 'wrong-connection', 'wrong-branch'):
        mutated = topology(2, 'COPY', name)
        assert mutated != fixture, name
    for name, bad_first in [('omitted', '00AA0301'), ('wrong-connection', 'BBAA0300'),
                            ('wrong-branch', 'BBAA03FE')]:
        observed = trace(Bank(topology(2, 'COPY', name)), steps)
        assert observed[1] == bad_first and observed[1] != fixtures['traces']['2:COPY'][1], name
    merged = trace(Bank(topology(2, 'COPY'), 'merged-state'), steps)
    assert merged[1] == 'BBBBBBBB' and merged[1] != 'BBAA0301'
    print(f'PASS: 6 literal topologies and traces; {sequences} reset/enable/hold sequences')
    print('PASS: stable g[0] paths, changed evidence binding, 9 invalid configurations, 5 executed mutations')
    print('Host-only checks; no C# HDL elaboration, HDL execution or hardware run.')


if __name__ == '__main__':
    main()
