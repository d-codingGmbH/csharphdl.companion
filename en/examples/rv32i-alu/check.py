#!/usr/bin/env python3
"""EX-116 bounded binary RV32I ALU contract, not a processor or ISA simulator."""
import json
from pathlib import Path

MASK = 0xffffffff

class InvalidInput(ValueError):
    pass


def uint(value, limit, name):
    if type(value) is not int or value < 0 or value > limit:
        raise InvalidInput(name)
    return value


def signed32(value):
    return value if value < 0x80000000 else value - 0x100000000


def alu(op, a, b, funct7=None, fault=None):
    # X, Z, booleans, negative host integers and values wider than 32 bits
    # are rejected rather than silently coerced into this binary profile.
    if fault == 'unknown_to_zero' and a == 'X':
        a = 0
    a = uint(a, MASK, 'a')
    b = uint(b, MASK, 'b')
    reg_ops = {'ADD', 'SUB', 'AND', 'OR', 'XOR', 'SLT', 'SLTU', 'SLL', 'SRL', 'SRA'}
    imm_ops = {'SLLI', 'SRLI', 'SRAI'}
    if op in reg_ops or op == 'SLTIU':
        if funct7 is not None:
            raise InvalidInput('unexpected funct7')
    elif op in imm_ops:
        if b > 31 and fault != 'immediate_masked':
            raise InvalidInput('immediate shift width')
        if type(funct7) is not int or not 0 <= funct7 <= 127:
            raise InvalidInput('funct7')
        required = 0x20 if op == 'SRAI' else 0
        if funct7 != required and fault != 'funct_ignored':
            raise InvalidInput('function bits do not match selected operation')
    else:
        raise InvalidInput('operation')

    if op == 'ADD':
        result = a + b
        return result if fault == 'unbounded_add' else result & MASK
    if op == 'SUB':
        return max(0, a - b) if fault == 'saturating_sub' else (a - b) & MASK
    if op == 'AND': return a & b
    if op == 'OR': return a | b
    if op == 'XOR': return a ^ b
    if op == 'SLT':
        return int(a < b) if fault == 'slt_unsigned' else int(signed32(a) < signed32(b))
    if op == 'SLTU':
        return int(signed32(a) < signed32(b)) if fault == 'sltu_signed' else int(a < b)
    if op == 'SLTIU':
        uint(b, 0xfff, 'imm12')
        extended = b if fault == 'sltiu_zeroextend' or b < 0x800 else b | 0xfffff000
        return int(a < extended)

    # Immediate encodings use five explicit bits. Register instructions select
    # rs2[4:0] by the RV32I-specific rule, not by the host language shift.
    amount = b if fault == 'unmasked_register_shift' and op in {'SLL', 'SRL', 'SRA'} else b & 31
    if op in {'SLL', 'SLLI'}:
        return (a << amount) & MASK
    if op in {'SRL', 'SRLI'}:
        return (signed32(a) >> amount) & MASK if fault == 'srl_as_sra' else a >> amount
    return a >> amount if fault == 'sra_as_srl' else (signed32(a) >> amount) & MASK


def write_registers(old, rd, value, fault=None):
    if not isinstance(old, list) or len(old) != 32:
        raise InvalidInput('register file')
    for x in old:
        uint(x, MASK, 'register value')
    if old[0] != 0:
        raise InvalidInput('x0 must read zero')
    uint(rd, 31, 'destination register')
    uint(value, MASK, 'ALU result')
    result = old.copy()
    if rd != 0 or fault == 'write_x0':
        result[rd] = value
    return result


def check(condition, text):
    if not condition:
        raise RuntimeError(text)


def evaluate(case, fault=None):
    return alu(case['op'], case['a'], case['b'], case.get('funct7'), fault)


def main():
    d = json.loads(Path(__file__).with_name('expected-values.json').read_text(encoding='utf-8'))
    cases = {x['name']: x for x in d['cases']}
    check(len(cases) == len(d['cases']), 'duplicate case name')
    for name, case in cases.items():
        actual = evaluate(case)
        check(actual == case['expected'], f'{name}: expected {case["expected"]:08x}, got {actual:08x}')
    for mutant in d['mutations']:
        observed = evaluate(cases[mutant['case']], mutant['fault'])
        check(observed == mutant['wrong'] and observed != cases[mutant['case']]['expected'],
              f'wrong or surviving mutant: {mutant}')

    baseline = [0] * 32
    baseline[1] = 0x12345678
    check(write_registers(baseline, 0, 0xffffffff) == baseline, 'x0 changed')
    after = write_registers(baseline, 1, 0x80000000)
    check(after[0] == 0 and after[1] == 0x80000000 and baseline[1] == 0x12345678, 'normal write')
    wrong = write_registers(baseline, 0, 0xffffffff, 'write_x0')
    check(wrong[0] == 0xffffffff and wrong != baseline, 'x0 mutation escaped')

    invalid = [
        ('unknown-X', lambda fault=None: alu('ADD', 'X', 1, fault=fault)),
        ('unknown-Z', lambda fault=None: alu('ADD', 'Z', 1, fault=fault)),
        ('missing-value', lambda fault=None: alu('ADD', None, 1, fault=fault)),
        ('boolean', lambda fault=None: alu('ADD', True, 1, fault=fault)),
        ('negative', lambda fault=None: alu('ADD', -1, 1, fault=fault)),
        ('too-wide', lambda fault=None: alu('ADD', 0x100000000, 1, fault=fault)),
        ('bad-op', lambda fault=None: alu('MUL', 1, 1, fault=fault)),
        ('immediate-32', lambda fault=None: alu('SLLI', 1, 32, 0, fault)),
        ('immediate-33', lambda fault=None: alu('SRLI', 1, 33, 0, fault)),
        ('slli-funct', lambda fault=None: alu('SLLI', 1, 1, 0x20, fault)),
        ('srli-funct', lambda fault=None: alu('SRLI', 1, 1, 0x20, fault)),
        ('srli-reserved-funct', lambda fault=None: alu('SRLI', 1, 1, 0x01, fault)),
        ('srai-reserved-funct', lambda fault=None: alu('SRAI', 1, 1, 0x21, fault)),
        ('srai-funct', lambda fault=None: alu('SRAI', 1, 1, 0, fault)),
        ('imm12-width', lambda fault=None: alu('SLTIU', 1, 0x1000, fault=fault)),
        ('unexpected-funct', lambda fault=None: alu('ADD', 1, 2, 0, fault)),
        ('bad-rd', lambda fault=None: write_registers(baseline, 32, 1, fault)),
    ]
    for name, fn in invalid:
        try: fn()
        except InvalidInput: continue
        raise RuntimeError(f'invalid input accepted: {name}')
    # These deliberately defective implementations must accept the exact bad
    # stimuli; that proves the rejection tests distinguish those faults.
    invalid_by_name = dict(invalid)
    for name, fault, wrong in [('unknown-X','unknown_to_zero',1),
                               ('immediate-32','immediate_masked',1),
                               ('slli-funct','funct_ignored',2)]:
        got = invalid_by_name[name](fault)
        check(got == wrong, f'invalid-case mutant did not trigger: {name}')
    print(f'EX-116: {len(cases)} fixed ALU cases, {len(d["mutations"])+4} detected mutants, '
          f'{len(invalid)} rejected invalid inputs; binary host model only')


if __name__ == '__main__':
    main()
