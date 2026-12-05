#!/usr/bin/env python3
"""Finite local ordering model, not a complete RVWMO or HDL simulation."""
import json
from pathlib import Path

BITS = {'R': 1, 'W': 2, 'I': 4, 'O': 8}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def uint(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def simulate(case, mutant=None):
    """Preceding operations already issued; following operations issue after fence.

    Their visible times use a deliberately simplified instant-response adapter. At
    equal time the earlier effects are observed before following effects.
    """
    pred, succ, fm, rs1, rd = (case.get(k) for k in ('pred', 'succ', 'fm', 'rs1', 'rd'))
    for name, value, maximum in [('pred', pred, 15), ('succ', succ, 15),
                                 ('fm', fm, 15), ('rs1', rs1, 31), ('rd', rd, 31)]:
        require(uint(value, maximum), f'invalid {name}')
    before, after = case.get('before'), case.get('after')
    require(type(before) is list and type(after) is list, 'actions must be lists')
    identifiers = set()
    for item in before:
        require(type(item) is list and len(item) == 3, 'before action')
        name, klass, moment = item
        require(type(name) is str and bool(name) and name not in identifiers, 'action id')
        require(type(klass) is str and klass in BITS and uint(moment, 100), 'before action values')
        identifiers.add(name)
    for item in after:
        require(type(item) is list and len(item) == 2, 'after action')
        name, klass = item
        require(type(name) is str and bool(name) and name not in identifiers, 'action id')
        require(type(klass) is str and klass in BITS, 'after action values')
        identifiers.add(name)

    # fm=8 with RW,RW is FENCE.TSO, deliberately implemented as stronger FENCE RW,RW.
    # Other nonzero mode settings are reserved and treated like normal fm=0.
    if mutant == 'registers_illegal' and (rs1 or rd):
        return {'error': 'illegal'}
    if mutant == 'reserved_illegal' and fm not in (0, 8):
        return {'error': 'illegal'}
    if mutant == 'null_illegal' and (pred == 0 or succ == 0):
        return {'error': 'illegal'}
    selected = []
    for _, klass, moment in before:
        bit = BITS[klass]
        if mutant == 'classify_io_as_memory':
            bit = {'I': BITS['R'], 'O': BITS['W']}.get(klass, bit)
        if pred & bit:
            selected.append(moment)
    finish = max([0] + selected) if succ != 0 else 0
    if mutant == 'always_nop':
        finish = 0
    if mutant == 'early_ready' and finish > 0:
        finish -= 1
    if mutant == 'tso_nop' and fm == 8 and pred == 3 and succ == 3:
        finish = 0
    if mutant == 'succ_ignored':
        finish = max([0] + selected)

    # Action order at the same instant is itself part of this local adapter:
    # preceding effects become observable before the newly issued following actions.
    events = [(moment, 0, idx, name, klass) for idx, (name, klass, moment) in enumerate(before)]
    events += [(finish, 1, idx, name, klass) for idx, (name, klass) in enumerate(after)]
    events.sort()
    return {'finish': finish, 'events': [[t, name, klass] for t, _, _, name, klass in events]}


def main():
    cases = json.loads(Path(__file__).with_name('expected-traces.json').read_text(encoding='utf-8'))
    for name, case in cases.items():
        actual = simulate(case)
        require(actual == case['expect'], f'{name}: {actual} != {case["expect"]}')
    # Explicitly predicted bad observations, not merely a mutant count.
    mutants = [
        ('always_nop', 'buffered-memory', 'finish', 0),
        ('early_ready', 'buffered-memory', 'finish', 1),
        ('classify_io_as_memory', 'device-output-input', 'finish', 0),
        ('classify_io_as_memory', 'device-input-output', 'finish', 0),
        ('tso_nop', 'tso-required-read-write', 'finish', 0),
        ('registers_illegal', 'ignored-registers', 'error', 'illegal'),
        ('reserved_illegal', 'reserved-mode', 'error', 'illegal'),
        ('null_illegal', 'hint-null-pred', 'error', 'illegal'),
        ('null_illegal', 'hint-null-succ', 'error', 'illegal'),
        ('succ_ignored', 'hint-null-succ', 'finish', 4),
    ]
    for fault, name, field, bad in mutants:
        actual = simulate(cases[name], fault)
        require(actual.get(field) == bad and actual != cases[name]['expect'],
                f'mutant {fault}/{name}: {actual}')
    # Reject malformed local model inputs, not ISA traps.
    broken = [
        {'pred': -1}, {'succ': 16}, {'fm': 16}, {'rd': 32}, {'rs1': True},
        {'pred': True}, {'before': [['a', 'X', 0]]},
        {'before': [['a', 'W', -1]]}, {'before': [['a', 'W', True]]},
        {'after': [['a', 'R'], ['a', 'I']]}, {'after': [['', 'R']]},
        {'before': [['x', 'W', 0]], 'after': [['x', 'R']]},
    ]
    template = {'pred': 2, 'succ': 1, 'fm': 0, 'rs1': 0, 'rd': 0,
                'before': [], 'after': []}
    for patch in broken:
        case = dict(template)
        case.update(patch)
        try:
            simulate(case)
        except ValueError:
            continue
        raise ValueError(f'accepted invalid input {patch}')
    print(f'EX-125: {len(cases)} fixed traces, {len(mutants)} executed mutations, '
          f'{len(broken)} malformed inputs passed')


if __name__ == '__main__':
    main()
