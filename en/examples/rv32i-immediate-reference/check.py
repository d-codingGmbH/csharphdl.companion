#!/usr/bin/env python3
"""Bounded bitfield exercise for RV32I immediates, not an instruction decoder."""
import json
from pathlib import Path


class InvalidInput(ValueError):
    pass


def integer(value, lower, upper, label):
    if type(value) is not int or not lower <= value <= upper:
        raise InvalidInput(label)
    return value


def extend_to_32(raw, width):
    return (raw - (1 << width) if raw & (1 << (width - 1)) else raw) & 0xffffffff


def decode(word, format_name, fault=None):
    integer(word, 0, 0xffffffff, 'word')
    if format_name == 'R':
        return None
    if format_name == 'I':
        raw, width = word >> 20, 12
    elif format_name == 'S':
        raw, width = ((word >> 25) << 5) | ((word >> 7) & 0x1f), 12
    elif format_name == 'B':
        bit11 = ((word >> (8 if fault == 'branch_bit11_from_8' else 7)) & 1) << 11
        low_shift = 0 if fault == 'branch_missing_low_zero' else 1
        raw = (((word >> 31) & 1) << 12) | bit11 | (((word >> 25) & 0x3f) << 5) | (((word >> 8) & 0xf) << low_shift)
        width = 13
    elif format_name == 'U':
        # U yields a 32-bit upper pattern already including twelve low zeros.
        return word & 0xfffff000
    elif format_name == 'J':
        bit11 = ((word >> (19 if fault == 'jump_bit11_from_19' else 20)) & 1) << 11
        low_shift = 0 if fault == 'jump_missing_low_zero' else 1
        raw = (((word >> 31) & 1) << 20) | (((word >> 12) & 0xff) << 12) | bit11 | (((word >> 21) & 0x3ff) << low_shift)
        width = 21
    else:
        raise InvalidInput('format')
    if fault == 'no_sign_extension':
        return raw
    return extend_to_32(raw, width)


def encode(format_name, value):
    """Encode only immediate fields plus a fixed, zero-register opcode template."""
    if format_name in ('I', 'S'):
        integer(value, -2048, 2047, 'imm12')
        bits = value & 0xfff
        return ((bits << 20) | 0x13) if format_name == 'I' else (((bits >> 5) << 25) | ((bits & 31) << 7) | 0x23)
    if format_name == 'B':
        integer(value, -4096, 4094, 'branch displacement')
        if value % 2:
            raise InvalidInput('branch displacement must be even')
        bits = value & 0x1fff
        return (((bits >> 12) & 1) << 31) | (((bits >> 5) & 63) << 25) | (((bits >> 1) & 15) << 8) | (((bits >> 11) & 1) << 7) | 0x63
    if format_name == 'J':
        integer(value, -1048576, 1048574, 'jump displacement')
        if value % 2:
            raise InvalidInput('jump displacement must be even')
        bits = value & 0x1fffff
        return (((bits >> 20) & 1) << 31) | (((bits >> 1) & 0x3ff) << 21) | (((bits >> 11) & 1) << 20) | (((bits >> 12) & 0xff) << 12) | 0x6f
    if format_name == 'U':
        integer(value, 0, 0xffffffff, 'upper bit pattern')
        if value & 0xfff:
            raise InvalidInput('U low bits must be zero')
        return value | 0x37
    raise InvalidInput('format is not encodable')


def check(condition, description):
    if not condition:
        raise RuntimeError(description)


def main():
    data = json.loads(Path(__file__).with_name('expected-values.json').read_text(encoding='utf-8'))
    cases = {x['name']: x for x in data['cases']}
    check(len(cases) == len(data['cases']), 'duplicate fixture name')
    for name, case in cases.items():
        word = int(case['word'], 16)
        expected = None if case['bits'] is None else int(case['bits'], 16)
        observed = decode(word, case['format'])
        check(observed == expected, f'{name}: {observed} != {expected}')
        if case['format'] != 'R':
            encoded = encode(case['format'], case['value'])
            check(encoded == word, f'{name}: encoded {encoded:08X}, expected {word:08X}')
    for mutant in data['mutations']:
        case = cases[mutant['case']]
        actual = decode(int(case['word'], 16), case['format'], mutant['fault'])
        check(actual == int(mutant['wrong'], 16), f'unexpected mutant result: {mutant}, {actual:08X}')
        check(actual != int(case['bits'], 16), f'mutation escaped: {mutant}')

    tested = 0
    # Independent numerical boundary and one-hot families. The full instruction
    # words above are separately fixed, so a shared encode/decode bug cannot hide.
    for fmt, values in [
        ('I', [-2048,-2047,-1025,-1,0,1,1023,2046,2047]),
        ('S', [-2048,-2047,-1025,-1,0,1,1023,2046,2047]),
        ('B', [-4096,-4094,-2048,-2,0,2,2046,2048,4092,4094] + [1 << x for x in range(1,12)]),
        ('J', [-1048576,-1048574,-524288,-2,0,2,524286,524288,1048572,1048574] + [1 << x for x in range(1,20)]),
        ('U', [0,0x1000,0x80000000,0xfffff000])]:
        for value in values:
            check(decode(encode(fmt, value), fmt) == value & 0xffffffff, f'roundtrip: {fmt} {value}')
            tested += 1

    invalid = [lambda: decode(-1,'I'), lambda: decode(0x100000000,'I'),
               lambda: decode(True,'I'), lambda: decode('X','I'), lambda: decode(0,'Z'),
               lambda: encode('R',0), lambda: encode('I',-2049), lambda: encode('I',2048),
               lambda: encode('S',-2049), lambda: encode('S',2048),
               lambda: encode('B',-4098), lambda: encode('B',4096), lambda: encode('B',1),
               lambda: encode('J',-1048578), lambda: encode('J',1048576), lambda: encode('J',-1),
               lambda: encode('U',-1), lambda: encode('U',0x100000000), lambda: encode('U',0x1001),
               lambda: encode('I',None), lambda: encode('B',True)]
    for i, attempt in enumerate(invalid):
        try:
            attempt()
        except InvalidInput:
            continue
        raise RuntimeError(f'invalid input accepted: {i}')
    print(f"EX-119: {len(cases)} fixed words, {tested} boundary/one-hot roundtrips, "
          f"{len(data['mutations'])} killed mutants, {len(invalid)} rejected inputs")


if __name__ == '__main__':
    main()
