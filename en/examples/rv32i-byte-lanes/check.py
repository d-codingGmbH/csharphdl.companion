#!/usr/bin/env python3
"""Bounded LP-02 byte-lane teaching model; no C# HDL or hardware execution."""

OPS = {'LB': (1, 'load', True), 'LBU': (1, 'load', False),
       'LH': (2, 'load', True), 'LHU': (2, 'load', False),
       'LW': (4, 'load', False), 'SB': (1, 'store', False),
       'SH': (2, 'store', False), 'SW': (4, 'store', False)}
RAM = 0x10000000
INITIAL = 0x807F01FF
ROM_VALUE = 0x12345678


def uint(value, upper, name):
    if type(value) is not int or not 0 <= value <= upper:
        raise ValueError(f'{name} must be an integer in 0..{upper}')


def run(op, base, imm, data=0, rd=1, fault=None):
    """One transaction; fresh, explicitly initialized binary memory for each call."""
    if op not in OPS:
        raise ValueError('unsupported operation')
    uint(base, 0xFFFFFFFF, 'base')
    uint(imm, 0xFFF, 'encoded imm12')
    uint(data, 0xFFFFFFFF, 'store data')
    uint(rd, 31, 'destination register')
    size, kind, signed = OPS[op]
    offset = imm if (imm < 0x800 or fault == 'unsigned_imm') else imm - 0x1000
    raw = base + offset
    address = raw if fault == 'no_wrap' else raw & 0xFFFFFFFF
    before = INITIAL
    out = dict(address=address, requests=0, trap=None, mask=None,
               aligned=None, write=None, load=None, after=before)
    if kind == 'load' and rd == 0 and fault == 'x0_shortcut':
        return out
    if address % size and fault != 'no_alignment':
        out['trap'] = kind + '-address-misaligned'
        return out
    # Bounds are on the complete byte range. No masked-off high-address aliases.
    end = address + size - 1
    allowed_rom = 0 <= address <= end <= 0xFFFF and kind == 'load'
    allowed_ram = RAM <= address <= end <= 0x1000FFFF
    if fault == 'rom_write' and 0 <= address <= end <= 0xFFFF:
        allowed_rom = True
    if not (allowed_rom or allowed_ram):
        out['trap'] = kind + '-access-fault'
        return out
    lane = address & 3
    if fault == 'big_endian':
        lane = 4 - size - lane
    aligned = address & ~3
    mask = ((1 << size) - 1) << lane
    if fault == 'wrong_mask':
        mask = (1 << size) - 1
    out.update(requests=1, mask=mask, aligned=aligned)
    source = INITIAL if aligned == RAM else ROM_VALUE if aligned == 0 else 0
    low = (1 << (8 * size)) - 1
    if kind == 'store':
        placed = (data & low) << (8 * lane)
        out['write'] = placed
        if aligned == RAM:
            if fault == 'full_store':
                out['after'] = placed
            else:
                bitmask = low << (8 * lane)
                out['after'] = (source & ~bitmask) | placed
    else:
        value = (source >> (8 * lane)) & low
        if signed and (value & (1 << (8 * size - 1))) and fault != 'no_sign':
            value |= 0xFFFFFFFF ^ low
        if rd != 0:
            out['load'] = value
    return out


# Fixed expected values are written down separately: not generated from run().
# mask/aligned/write are None when prechecks reject before any bus request.
def expected(address, requests=0, trap=None, mask=None, aligned=None, write=None,
             load=None, after=0x807F01FF):
    return dict(address=address, requests=requests, trap=trap, mask=mask,
                aligned=aligned, write=write, load=load, after=after)


def main():
    cases = [
        ('lb0', ('LB', RAM, 0), {}, expected(RAM, 1, mask=1, aligned=RAM, load=0xFFFFFFFF)),
        ('lb1', ('LB', RAM, 1), {}, expected(RAM+1, 1, mask=2, aligned=RAM, load=1)),
        ('lb2', ('LB', RAM, 2), {}, expected(RAM+2, 1, mask=4, aligned=RAM, load=0x7F)),
        ('lb3', ('LB', RAM, 3), {}, expected(RAM+3, 1, mask=8, aligned=RAM, load=0xFFFFFF80)),
        ('lbu0', ('LBU', RAM, 0), {}, expected(RAM, 1, mask=1, aligned=RAM, load=0xFF)),
        ('lbu3', ('LBU', RAM, 3), {}, expected(RAM+3, 1, mask=8, aligned=RAM, load=0x80)),
        ('lh0', ('LH', RAM, 0), {}, expected(RAM, 1, mask=3, aligned=RAM, load=0x1FF)),
        ('lh2', ('LH', RAM, 2), {}, expected(RAM+2, 1, mask=12, aligned=RAM, load=0xFFFF807F)),
        ('lhu2', ('LHU', RAM, 2), {}, expected(RAM+2, 1, mask=12, aligned=RAM, load=0x807F)),
        ('lw', ('LW', RAM, 0), {}, expected(RAM, 1, mask=15, aligned=RAM, load=0x807F01FF)),
        ('sb0', ('SB', RAM, 0), {'data':0x12345678}, expected(RAM, 1, mask=1, aligned=RAM, write=0x78, after=0x807F0178)),
        ('sb1', ('SB', RAM, 1), {'data':0x12345678}, expected(RAM+1, 1, mask=2, aligned=RAM, write=0x7800, after=0x807F78FF)),
        ('sb2', ('SB', RAM, 2), {'data':0x12345678}, expected(RAM+2, 1, mask=4, aligned=RAM, write=0x780000, after=0x807801FF)),
        ('sb3', ('SB', RAM, 3), {'data':0x12345678}, expected(RAM+3, 1, mask=8, aligned=RAM, write=0x78000000, after=0x787F01FF)),
        ('sh0', ('SH', RAM, 0), {'data':0x12345678}, expected(RAM, 1, mask=3, aligned=RAM, write=0x5678, after=0x807F5678)),
        ('sh2', ('SH', RAM, 2), {'data':0x12345678}, expected(RAM+2, 1, mask=12, aligned=RAM, write=0x56780000, after=0x567801FF)),
        ('sw', ('SW', RAM, 0), {'data':0x12345678}, expected(RAM, 1, mask=15, aligned=RAM, write=0x12345678, after=0x12345678)),
        ('negative-imm', ('LW', RAM+4, 0xFFC), {}, expected(RAM, 1, mask=15, aligned=RAM, load=0x807F01FF)),
        ('positive-imm', ('LBU', RAM, 3), {}, expected(RAM+3, 1, mask=8, aligned=RAM, load=0x80)),
        ('wrap', ('LBU', 0xFFFFFFFF, 1), {}, expected(0, 1, mask=1, aligned=0, load=0x78)),
        ('wrap-fault', ('LB', 0, 0xFFF), {}, expected(0xFFFFFFFF, trap='load-access-fault')),
        ('load-x0', ('LB', RAM, 0), {'rd':0}, expected(RAM, 1, mask=1, aligned=RAM)),
        ('load-x0-fault', ('LB', 0x10010000, 0), {'rd':0}, expected(0x10010000, trap='load-access-fault')),
        ('half-misaligned', ('LH', RAM, 1), {}, expected(RAM+1, trap='load-address-misaligned')),
        ('word-misaligned', ('SW', RAM, 2), {'data':0x12345678}, expected(RAM+2, trap='store-address-misaligned')),
        ('misalign-before-range', ('LH', 0x1000FFFF, 0), {}, expected(0x1000FFFF, trap='load-address-misaligned')),
        ('end-byte', ('LBU', 0x1000FFFF, 0), {}, expected(0x1000FFFF, 1, mask=8, aligned=0x1000FFFC, load=0)),
        ('outside', ('LW', 0x10010000, 0), {}, expected(0x10010000, trap='load-access-fault')),
        ('rom-write', ('SW', 0, 0), {'data':0x12345678}, expected(0, trap='store-access-fault')),
        ('rom-read', ('LW', 0, 0), {}, expected(0, 1, mask=15, aligned=0, load=0x12345678)),
    ]
    by_name = {row[0]: row for row in cases}
    for name, args, kwargs, expected_result in cases:
        got = run(*args, **kwargs)
        if got != expected_result:
            raise RuntimeError(f'{name}: expected {expected_result}, got {got}')
    mutations = [
        ('wrong_mask', 'sb2', 'mask', 1),
        ('big_endian', 'lb0', 'load', 0xFFFFFF80),
        ('no_sign', 'lb3', 'load', 0x80),
        ('no_sign', 'lh2', 'load', 0x807F),
        ('x0_shortcut', 'load-x0', 'requests', 0),
        ('x0_shortcut', 'load-x0-fault', 'trap', None),
        ('no_alignment', 'half-misaligned', 'trap', None),
        ('rom_write', 'rom-write', 'requests', 1),
        ('full_store', 'sb1', 'after', 0x7800),
        ('unsigned_imm', 'negative-imm', 'address', RAM+0x1000),
        ('no_wrap', 'wrap', 'trap', 'load-access-fault'),
    ]
    for fault, name, field, wrong in mutations:
        _, args, kwargs, correct = by_name[name]
        got = run(*args, **kwargs, fault=fault)
        if got[field] != wrong or got[field] == correct[field]:
            raise RuntimeError(f'mutation {fault} on {name} was not detected: {got}')
    invalid = [('NOPE', RAM, 0), ('LW', True, 0), ('LW', -1, 0),
               ('LW', 0x100000000, 0), ('LW', RAM, -1), ('LW', RAM, 4096)]
    for args in invalid:
        try:
            run(*args)
        except ValueError:
            pass
        else:
            raise RuntimeError(f'invalid input accepted: {args}')
    for kwargs in ({'data': True}, {'data': -1}, {'data': 0x100000000},
                   {'rd': True}, {'rd': -1}, {'rd': 32}):
        try:
            run('LW', RAM, 0, **kwargs)
        except ValueError:
            pass
        else:
            raise RuntimeError(f'invalid input accepted: {kwargs}')
    print(f'EX-122: {len(cases)} fixed cases, {len(mutations)} executed mutations, {len(invalid)+6} invalid inputs passed')


if __name__ == '__main__':
    main()
