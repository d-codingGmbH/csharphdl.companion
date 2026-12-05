#!/usr/bin/env python3
"""Independent fixed-value cross-check; never imports the producer implementation."""
import copy
import json
import subprocess
import sys
from pathlib import Path


class Mismatch(Exception):
    pass


def need(condition, text):
    if not condition:
        raise Mismatch(text)


def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(word):
    """Independent bit-field check for only the formats in this finite program."""
    op = word & 0x7f
    rd, f3, rs1, rs2 = (word >> 7) & 31, (word >> 12) & 7, (word >> 15) & 31, (word >> 20) & 31
    if op == 0x37:
        return {'operation': 'LUI', 'rd': rd, 'imm': word & 0xfffff000}
    if op in (0x13, 0x03):
        name = {(0x13, 0): 'ADDI', (0x13, 7): 'ANDI', (0x03, 2): 'LW', (0x03, 4): 'LBU'}.get((op, f3))
        need(name is not None, 'unsupported I encoding')
        return {'operation': name, 'rd': rd, 'rs1': rs1, 'imm': sx((word >> 20) & 0xfff, 12)}
    if op == 0x23:
        need(f3 == 0, 'unsupported store encoding')
        imm = ((word >> 25) << 5) | ((word >> 7) & 31)
        return {'operation': 'SB', 'rs1': rs1, 'rs2': rs2, 'imm': sx(imm, 12)}
    if op == 0x63:
        need(f3 == 0, 'unsupported branch encoding')
        imm = (((word >> 31) & 1) << 12) | (((word >> 7) & 1) << 11) | (((word >> 25) & 0x3f) << 5) | (((word >> 8) & 0xf) << 1)
        return {'operation': 'BEQ', 'rs1': rs1, 'rs2': rs2, 'imm': sx(imm, 13)}
    if op == 0x6f:
        imm = (((word >> 31) & 1) << 20) | (((word >> 12) & 0xff) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 0x3ff) << 1)
        return {'operation': 'JAL', 'rd': rd, 'imm': sx(imm, 21)}
    if word == 0x00100073:
        return {'operation': 'EBREAK'}
    raise Mismatch('unknown or malformed word')


def hex_word(s):
    need(type(s) is str and len(s) == 8 and all(c in '0123456789ABCDEF' for c in s), 'expected 8 uppercase hex characters')
    return int(s, 16)


def check_program(program):
    need(type(program) is list and len(program) == 13, 'program length')
    for index, item in enumerate(program):
        need(type(item) is dict and 'word' in item and 'pc' in item, 'program item')
        pc, word = hex_word(item['pc']), hex_word(item['word'])
        need(pc == 4 * index, f'instruction address {index}')
        claimed = {k: v for k, v in item.items() if k not in ('pc', 'word')}
        need(json.dumps(decode(word), sort_keys=True) == json.dumps(claimed, sort_keys=True), f'decoded fields at {item["pc"]}')
    # Separately check intended control-flow targets and link, not only fields.
    need(hex_word(program[6]['pc']) + program[6]['imm'] == 0x10, 'BEQ target must be 0x10')
    need(hex_word(program[10]['pc']) + program[10]['imm'] == 0x30, 'JAL target must be 0x30')
    need(hex_word(program[10]['pc']) + 4 == 0x2c and program[10]['rd'] == 7, 'JAL link')
    need(program[12]['word'] == '00100073' and program[12]['pc'] == '00000030', 'EBREAK encoding and PC')


def compare(actual, expected):
    # JSON-canonical equality is type-sensitive (True must not equal integer 1).
    need(type(actual) is dict and json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
         f'EX-128 evidence differs: expected {expected!r}, got {actual!r}')


def prove_mutants(actual, expected):
    variations = []
    def variant(label, mutate):
        obj = copy.deepcopy(actual)
        mutate(obj)
        variations.append((label, obj))
    variant('sequential-instead-of-jump', lambda v: v['pcs'].append('0000002C'))
    variant('wrong-jump-link', lambda v: v['registers'].__setitem__('x7', '00000030'))
    variant('missing-wait-count', lambda v: v.__setitem__('ram_wait_edges', 1))
    variant('missing-wait-trace', lambda v: v['bus_trace'].pop(8))
    variant('unstable-wait-payload', lambda v: v['bus_trace'][8].__setitem__('data', '00000000'))
    variant('double-ram-acceptance', lambda v: v['bus_trace'].insert(10, copy.deepcopy(v['bus_trace'][9])))
    variant('missing-ram-rearm-bubble', lambda v: v['bus_trace'].pop(10))
    variant('wrong-output-byte', lambda v: v.__setitem__('output_values', ['35']))
    variant('duplicate-ram-write', lambda v: v.__setitem__('ram_writes', 2))
    variant('duplicate-device-input', lambda v: v.__setitem__('input_transfers', 2))
    variant('duplicate-device-output', lambda v: v.__setitem__('output_transfers', 2))
    variant('read-fault-wrong-pc', lambda v: v['fault'].__setitem__('pc', '00000030'))
    variant('x0-write', lambda v: v['registers'].__setitem__('x0', '00000001'))
    for label, obj in variations:
        try:
            compare(obj, expected)
        except Mismatch:
            continue
        raise Mismatch('trace mutation escaped: ' + label)
    return len(variations)


def prove_word_mutants(program):
    trials = []
    for name, index, word in [('beq-offset', 6, 'FE020EE3'), ('jal-offset', 10, '004003EF'), ('ebreak-encoding', 12, '00000073')]:
        trial = copy.deepcopy(program)
        trial[index]['word'] = word
        trials.append((name, trial))
    for name, trial in trials:
        try:
            check_program(trial)
        except Mismatch:
            continue
        raise Mismatch('word mutation escaped: ' + name)
    return len(trials)


def main():
    need(sys.argv[1:] in ([], ['--static']), 'use no arguments or --static')
    fixture = json.loads(Path(__file__).with_name('erwartung.json').read_text(encoding='utf-8'))
    need(type(fixture) is dict and set(fixture) == {'program', 'evidence'}, 'fixture shape')
    check_program(fixture['program'])
    words = prove_word_mutants(fixture['program'])
    if sys.argv[1:] == ['--static']:
        print(f'EX-129 static: {len(fixture["program"])} words, {words} executed word mutations passed; producer NOT checked')
        return
    producer = Path(__file__).resolve().parents[1] / 'lp02-programmspur' / 'pruefung.py'
    need(producer.is_file(), f'EX-128 producer unavailable: {producer.name}')
    producer_program = json.loads(producer.with_name('programm.json').read_text(encoding='utf-8'))
    need(type(producer_program) is list and all(type(x) is dict and 'pc' in x and 'word' in x for x in producer_program), 'EX-128 program format')
    need([(x['pc'], x['word']) for x in producer_program] == [(x['pc'], x['word']) for x in fixture['program']], 'EX-128 ROM differs from independent literals')
    process = subprocess.run([sys.executable, str(producer), '--json'], capture_output=True, text=True, check=False)
    need(process.returncode == 0, f'EX-128 execution failed (exit {process.returncode}): {process.stderr}')
    try:
        actual = json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise Mismatch(f'EX-128 stdout is not one JSON object: {exc}') from exc
    compare(actual, fixture['evidence'])
    traces = prove_mutants(actual, fixture['evidence'])
    print(f'EX-129: {len(fixture["program"])} independently decoded words and matching EX-128 ROM, {words} word mutations, real EX-128 JSON comparison and {traces} executed trace mutations passed')


if __name__ == '__main__':
    try:
        main()
    except (Mismatch, OSError, ValueError) as exc:
        print(f'EX-129 failed: {exc}', file=sys.stderr)
        sys.exit(1)
