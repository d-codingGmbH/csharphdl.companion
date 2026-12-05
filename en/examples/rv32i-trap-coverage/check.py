#!/usr/bin/env python3
"""Bounded operation model for LP-02 trap scenarios, not an ISA simulator."""
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def u32(value):
    return type(value) is int and 0 <= value <= 0xffffffff


def run(case, mutant=None):
    require(type(case) is dict and set(case) == {'input', 'expected'}, 'scenario fields')
    ins = case['input']
    require(type(ins) is dict and type(ins.get('kind')) is str, 'input format')
    kind = ins['kind']
    pc, x1, x2, memory, reads = 0x100, 0x11111111, 0x22222222, 0x12345678, 0
    result = []
    def record(reason=None, address=None):
        result.append([f'{pc:08X}', f'{x1:08X}', f'{x2:08X}', f'{memory:08X}', reason,
                       None if address is None else f'{address:08X}', reads])
    def fetch(target):
        if not 0 <= target <= 0xfffc:
            record('fetch-access', target)
        else:
            record()
    if kind == 'system':
        require(set(ins) == {'kind', 'operation'} and ins['operation'] in {'ECALL', 'EBREAK'}, 'system operation')
        if mutant == 'advance_trap': pc += 4
        reason = ins['operation'].lower()
        if reason == 'ebreak' and mutant == 'same_break': reason = 'ecall'
        record(reason)
    elif kind == 'decode':
        require(set(ins) == {'kind', 'encoding'} and ins['encoding'] in {'FFFFFFFF', '02111193'}, 'encoding outside sample')
        # The EEI explicitly chooses an illegal trap for these two selected encodings.
        if mutant == 'illegal_commit': x1 = 0
        record('illegal')
    elif kind == 'fetch':
        require(set(ins) == {'kind', 'address'} and u32(ins['address']) and ins['address'] % 4 == 0, 'fetch input')
        pc = ins['address']
        fetch(pc)
    elif kind in {'load', 'store'}:
        keys = {'kind', 'address', 'width', 'rd'} if kind == 'load' else {'kind', 'address', 'width', 'value'}
        require(set(ins) == keys and u32(ins['address']) and type(ins['width']) is int and ins['width'] in (1, 2, 4), 'memory input')
        address, width = ins['address'], ins['width']
        if kind == 'load':
            require(type(ins['rd']) is int and 0 <= ins['rd'] <= 31, 'destination')
            require(ins['rd'] in (0, 1), 'bounded model only represents x0 and x1 as destinations')
        else:
            require(u32(ins['value']), 'store value')
        if kind == 'load' and ins['rd'] == 0 and mutant == 'skip_x0':
            pc += 4
            record()
        elif address % width:
            if kind == 'load' and mutant == 'load_write_before_trap': x1 = memory
            if kind == 'store' and mutant == 'store_before_trap': memory = ins['value']
            record(kind + '-alignment', address)
        else:
            end = address + width - 1
            in_rom = 0 <= address <= end <= 0xffff
            in_ram = 0x10000000 <= address <= end <= 0x1000ffff
            allowed = in_ram or (kind == 'load' and in_rom)
            if not allowed:
                if kind == 'store' and mutant == 'alias_access':
                    memory = ins['value']
                    pc += 4
                    record()
                else:
                    record(kind + '-access', address)
            else:
                require(address == 0x10000000 and width == 4, 'allowed access outside bounded model')
                if kind == 'load':
                    reads += 1
                    if ins['rd'] == 1: x1 = memory
                else:
                    memory = ins['value']
                pc += 4
                record()
    elif kind == 'branch':
        require(set(ins) == {'kind', 'taken', 'offset'} and type(ins['taken']) is bool and type(ins['offset']) is int and -4096 <= ins['offset'] <= 4094 and ins['offset'] % 2 == 0, 'branch input')
        target = (pc + ins['offset']) & 0xffffffff
        if (ins['taken'] or mutant == 'check_untaken') and target % 4:
            record('instruction-alignment', target)
        else:
            pc = target if ins['taken'] else pc + 4
            record()
    elif kind == 'jalr':
        require(set(ins) == {'kind', 'rs1', 'immediate', 'fetch_after'} and u32(ins['rs1']) and type(ins['immediate']) is int and -2048 <= ins['immediate'] <= 2047 and type(ins['fetch_after']) is bool, 'jalr input')
        target = ((ins['rs1'] + ins['immediate']) & 0xffffffff) & ~1
        if target % 4:
            if mutant == 'jalr_early_link': x1 = pc + 4
            record('instruction-alignment', target)
        else:
            x1 = pc + 4
            pc = target
            record()
            if ins['fetch_after']:
                if mutant == 'rollback_link': x1 = 0x11111111
                fetch(pc)
    else:
        raise ValueError('unknown scenario')
    return result


def main():
    cases = json.loads(Path(__file__).with_name('expected-cases.json').read_text(encoding='utf-8'))
    for name, case in cases.items():
        got = run(case)
        require(got == case['expected'], f'{name}: expected {case["expected"]}, got {got}')
    mutations = [
        ('advance_trap', 'ecall', 0, 0, '00000104'),
        ('same_break', 'ebreak', 0, 4, 'ecall'),
        ('illegal_commit', 'illegal', 0, 1, '00000000'),
        ('load_write_before_trap', 'load_align', 0, 1, '12345678'),
        ('skip_x0', 'load_access_x0', 0, 4, None),
        ('skip_x0', 'load_success_x0', 0, 6, 0),
        ('store_before_trap', 'store_align', 0, 3, 'DEADBEEF'),
        ('alias_access', 'store_access', 0, 3, 'DEADBEEF'),
        ('check_untaken', 'branch_untaken', 0, 4, 'instruction-alignment'),
        ('jalr_early_link', 'jalr_unaligned', 0, 1, '00000104'),
        ('rollback_link', 'jalr_then_fetch', 1, 1, '11111111'),
    ]
    for mutant, name, snapshot, field, wrong in mutations:
        got = run(cases[name], mutant)
        require(got[snapshot][field] == wrong and got != cases[name]['expected'],
                f'undetected mutation {mutant} in {name}')
    malformed = [ {'input':{'kind':'unknown'}, 'expected':[]},
                  {'input':{'kind':'decode','encoding':'11111111'}, 'expected':[]},
                  {'input':{'kind':'system','operation':'ECALL','extra':1}, 'expected':[]},
                  {'input':{'kind':'branch','taken':1,'offset':2}, 'expected':[]} ]
    for case in malformed:
        try:
            run(case)
        except ValueError:
            continue
        raise ValueError(f'invalid scenario accepted: {case}')
    print(f'EX-124: {len(cases)} fixed scenarios, {len(mutations)} executed mutants, {len(malformed)} invalid inputs passed')


if __name__ == '__main__':
    main()
