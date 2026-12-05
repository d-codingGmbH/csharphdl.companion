#!/usr/bin/env python3
"""Independent bounded control-flow transitions, not a complete ISA simulator."""
import json
from pathlib import Path


class InvalidInput(ValueError):
    pass


def integer(x, lo, hi, label):
    if type(x) is not int or not lo <= x <= hi:
        raise InvalidInput(label)
    return x


def bits(x):
    return f'{x:08X}'


def signed(x):
    return x if x < 0x80000000 else x - 0x100000000


def transition(case, fault=None):
    pc = integer(case['pc'], 0, 0xffffffff, 'pc')
    if pc & 3:
        raise InvalidInput('instruction PC must be aligned')
    op = case['op']
    branches = {'BEQ', 'BNE', 'BLT', 'BGE', 'BLTU', 'BGEU'}
    if op in branches:
        a = integer(case['a'], 0, 0xffffffff, 'source a')
        b = integer(case['b'], 0, 0xffffffff, 'source b')
        imm = integer(case['imm'], -4096, 4094, 'branch displacement')
        if imm & 1:
            raise InvalidInput('branch displacement must be even')
        tests = {'BEQ': a == b, 'BNE': a != b,
                 'BLT': signed(a) < signed(b), 'BGE': signed(a) >= signed(b),
                 'BLTU': a < b, 'BGEU': a >= b}
        if fault == 'unsigned_for_signed':
            tests['BLT'], tests['BGE'] = a < b, a >= b
        taken = tests[op]
        rd, value = None, None
    elif op in {'JAL', 'JALR'}:
        taken = None
        rd = integer(case['rd'], 0, 31, 'destination')
        value = integer(case['rd_before'], 0, 0xffffffff, 'destination before instruction')
        if rd == 0 and value != 0:
            raise InvalidInput('x0 before instruction')
        imm = integer(case['imm'], -1048576 if op == 'JAL' else -2048,
                      1048574 if op == 'JAL' else 2047, 'jump displacement')
        if op == 'JAL' and imm & 1:
            raise InvalidInput('JAL displacement must be even')
        if op == 'JALR':
            a = integer(case['a'], 0, 0xffffffff, 'JALR source')
    else:
        raise InvalidInput('operation')
    fetch_after = case.get('fetch_after', False)
    if type(fetch_after) is not bool:
        raise InvalidInput('fetch flag')

    def wrap(x):
        return x if fault == 'no_32bit_wrap' else x & 0xffffffff

    link = wrap(pc + 4)
    if op == 'JALR':
        target = wrap(a + imm)
        if fault != 'jalr_no_bit0_clear':
            target &= ~1
        if fault == 'jalr_clear_two_bits':
            target &= ~2
    else:
        base = link if fault == 'relative_pc_plus4' else pc
        target = wrap(base + imm)
    if op in branches:
        new_pc = target if taken else link
    else:
        new_pc = target
    link_enabled = op in {'JAL', 'JALR'} and (rd != 0 or fault == 'write_x0')
    if link_enabled and fault == 'early_link_commit':
        value = link
    check_target = (taken if op in branches else True) or (op in branches and fault == 'always_align_branch')
    trap = None
    fetch = None
    if check_target and target & 3:
        new_pc = pc
        trap = {'cause': 'instruction-address-misaligned', 'pc': bits(pc), 'address': bits(target)}
    else:
        if link_enabled:
            value = link
        if fetch_after:
            if 0 <= new_pc <= 0xfffc:
                fetch = 'ok'
            else:
                fetch = 'fault'
                trap_pc = pc if fault == 'fetch_fault_at_jump' else new_pc
                trap = {'cause': 'instruction-access-fault', 'pc': bits(trap_pc), 'address': bits(new_pc)}
    return {'pc': bits(new_pc), 'rd_value': None if rd is None else bits(value),
            'taken': taken, 'trap': trap, 'fetch': fetch}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    data = json.loads(Path(__file__).with_name('expected-values.json').read_text(encoding='utf-8'))
    cases = {c['name']: c for c in data['cases']}
    check(len(cases) == len(data['cases']), 'duplicate case')
    for name, case in cases.items():
        actual = transition(case['input'])
        check(actual == case['expected'], f'{name}: {actual} != {case["expected"]}')
    for mutant in data['mutations']:
        case = cases[mutant['case']]
        actual = transition(case['input'], mutant['fault'])
        check(actual == mutant['wrong'], f'unexpected mutation result: {mutant}, {actual}')
        check(actual != case['expected'], f'mutation escaped: {mutant}')

    base = {'op': 'BEQ', 'pc': 0, 'a': 0, 'b': 0, 'imm': 0}
    def modified(**changes):
        return {**base, **changes}
    invalid = [modified(pc=-1), modified(pc=0x100000000), modified(pc=2), modified(pc=True),
               modified(a='X'), modified(a=-1), modified(b=0x100000000), modified(imm=1),
               modified(imm=-4098), modified(imm=4096), modified(op='JAL', rd=32, rd_before=0),
               modified(op='JAL', rd=0, rd_before=1), modified(op='JAL', rd=1, rd_before=0, imm=1),
               modified(op='JAL', rd=1, rd_before=0, imm=1048576),
               modified(op='JALR', rd=1, rd_before=0, imm=-2049),
               modified(op='JALR', rd=1, rd_before=0, imm=2048),
               modified(fetch_after='X'), modified(op='UNKNOWN')]
    for i, item in enumerate(invalid):
        try:
            transition(item)
        except InvalidInput:
            continue
        raise RuntimeError(f'invalid case accepted: {i}')
    print(f"EX-121: {len(cases)} fixed transitions, {len(data['mutations'])} killed mutants, {len(invalid)} rejected inputs")


if __name__ == '__main__':
    main()
