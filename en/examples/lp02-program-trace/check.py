#!/usr/bin/env python3
"""Bounded instruction/transaction teaching model for the fixed LP-02 program."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MASK32 = 0xffffffff
STATUS, INPUT, OUTPUT, RAM = 0x20000000, 0x20000004, 0x20000008, 0x10000000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(value, upper, field):
    require(type(value) is int and 0 <= value <= upper, f'invalid {field}')


def signed(value, width):
    uint(value, (1 << width) - 1, 'encoded immediate')
    return value - (1 << width) if value & (1 << (width-1)) else value


def load_rom():
    entries = json.loads((HERE / 'program.json').read_text(encoding='utf-8'))
    require(type(entries) is list and len(entries) == 13, 'ROM entries')
    rom = {}
    for index, entry in enumerate(entries):
        require(type(entry) is dict and set(entry) == {'pc','word','assembly'}, 'ROM format')
        for key in ('pc','word'):
            require(type(entry[key]) is str and len(entry[key]) == 8 and
                    all(c in '0123456789ABCDEF' for c in entry[key]), 'ROM hex')
        require(type(entry['assembly']) is str and bool(entry['assembly']), 'assembly annotation')
        address, word = int(entry['pc'],16), int(entry['word'],16)
        require(address == 4*index, 'ROM address or duplicate')
        rom[address] = word
    return rom


def simulate(rom, fault=False, mutant=None):
    require(type(rom) is dict and set(rom) == set(range(0,0x34,4)), 'ROM address domain')
    require(type(fault) is bool, 'fault flag')
    for addr, word in rom.items():
        uint(addr, MASK32, 'ROM address'); uint(word, MASK32, 'word')
    require(mutant in (None,'no_inversion','write_during_stall','jal_link','jal_target',
                       'wrong_status','output_not_consumed','unstable_payload'), 'mutation')
    rom = dict(rom)
    if fault:
        rom[0x0c] = 0x00308023  # SB x3,0(x1): separate deliberate program variant
    registers = [0]*32
    pc, ram, buffer, armed = 0, 0, None, False
    input_values, output_values, pcs = [], [], []
    bus_trace = []
    ram_writes, waits, events = 0, 0, 0
    # Reset was applied: a subsequent valid-low rising edge rearms MMIO-1.
    bus_trace.append({'phase':'idle', 'valid':0, 'ready':0})
    armed = True
    trap = None

    def put(rd, value):
        uint(rd,31,'rd'); uint(value, MASK32,'register value')
        if rd:
            registers[rd] = value
        registers[0] = 0

    def transaction(address, op, mask, data):
        nonlocal ram, buffer, armed, ram_writes, waits
        uint(address, MASK32, 'bus address'); uint(mask,15,'lane mask'); uint(data,MASK32,'bus data')
        require(op in ('read','write') and mask in (1,15), 'transaction domain')
        payload = {'address':f'{address:08X}', 'operation':op, 'mask':mask, 'data':f'{data:08X}'}
        if address in (STATUS,INPUT,OUTPUT):
            require(armed, 'missing MMIO rearm bubble')
            allowed = ((address == STATUS and op == 'read' and mask == 15) or
                       (address == INPUT and op == 'write' and mask == 1) or
                       (address == OUTPUT and op == 'read' and mask == 1))
            if allowed and address == INPUT:
                require(buffer is None, 'unexpected full INPUT stall outside fixed trace')
            if allowed and address == OUTPUT:
                require(buffer is not None, 'unexpected empty OUTPUT stall outside fixed trace')
            bus_trace.append(dict(payload,phase='accept',valid=1,ready=1,error=not allowed))
            armed = False
            if not allowed:
                bus_trace.append({'phase':'idle','valid':0,'ready':0})
                armed = True
                return None, 'store-access-fault' if op == 'write' else 'load-access-fault'
            if address == INPUT:
                input_values.append(data & 0xff)
                buffer = (data & 0xff) ^ (0 if mutant == 'no_inversion' else 0xff)
                value = None
            elif address == STATUS:
                value = (1 if buffer is None else 2)
                if mutant == 'wrong_status': value = 0
            else:
                value = buffer
                output_values.append(value)
                if mutant != 'output_not_consumed': buffer = None
            # A full, explicitly modeled valid-low rising edge satisfies MMIO-1 rearm.
            bus_trace.append({'phase':'idle','valid':0,'ready':0})
            armed = True
            return value, None
        if address == RAM and mask == 1:
            if op == 'read':
                bus_trace.append(dict(payload,phase='accept',valid=1,ready=1,error=False))
                bus_trace.append({'phase':'idle','valid':0,'ready':0})
                return ram, None
            for tick in range(2):
                observed = dict(payload)
                if mutant == 'unstable_payload' and tick == 1:
                    observed['data'] = '00000000'
                bus_trace.append(dict(observed,phase='stall',valid=1,ready=0,error=False))
                waits += 1
                if mutant == 'write_during_stall':
                    ram = data & 0xff
                    ram_writes += 1
            bus_trace.append(dict(payload,phase='accept',valid=1,ready=1,error=False))
            ram = data & 0xff
            ram_writes += 1
            bus_trace.append({'phase':'idle','valid':0,'ready':0})
            # Observations are returned so the test independently verifies request stability.
            return None, None
        bus_trace.append(dict(payload,phase='accept',valid=1,ready=1,error=True))
        bus_trace.append({'phase':'idle','valid':0,'ready':0})
        return None, 'store-access-fault' if op == 'write' else 'load-access-fault'

    for _ in range(40):
        require(pc in rom and pc % 4 == 0, f'unsupported fetch {pc:08X}')
        word = rom[pc]
        opcode, rd, f3, rs1, rs2 = word & 0x7f, (word>>7)&31, (word>>12)&7, (word>>15)&31, (word>>20)&31
        next_pc = (pc + 4) & MASK32
        if word == 0x00100073:
            trap = {'cause':'breakpoint','pc':f'{pc:08X}'}
            break
        if opcode == 0x37:  # LUI
            put(rd, word & 0xfffff000)
        elif opcode == 0x13 and f3 in (0,7):  # ADDI or ANDI
            imm = signed(word >> 20, 12)
            value = ((registers[rs1] + imm) & MASK32) if f3 == 0 else (registers[rs1] & (imm & MASK32))
            put(rd, value)
        elif opcode == 0x23 and f3 == 0:  # SB
            imm = signed(((word>>25)<<5) | ((word>>7)&31),12)
            address = (registers[rs1] + imm) & MASK32
            require((address & 3) == 0, 'only lane 0 in this bounded program')
            _, error = transaction(address,'write',1,registers[rs2] & 0xff)
            if error:
                trap = {'cause':error,'pc':f'{pc:08X}'}
                break
        elif opcode == 0x03 and f3 in (2,4):  # LW or LBU
            imm = signed(word>>20,12)
            address = (registers[rs1]+imm) & MASK32
            require((address & 3) == 0, 'only lane 0 in this bounded program')
            value, error = transaction(address,'read',15 if f3 == 2 else 1,0)
            if error:
                trap = {'cause':error,'pc':f'{pc:08X}'}
                break
            put(rd,value)
        elif opcode == 0x63 and f3 == 0:  # BEQ
            imm = (((word>>31)&1)<<12) | (((word>>7)&1)<<11) | (((word>>25)&0x3f)<<5) | (((word>>8)&0xf)<<1)
            if registers[rs1] == registers[rs2]:
                next_pc = (pc + signed(imm,13)) & MASK32
        elif opcode == 0x6f:  # JAL
            imm = (((word>>31)&1)<<20) | (((word>>12)&0xff)<<12) | (((word>>20)&1)<<11) | (((word>>21)&0x3ff)<<1)
            put(rd, (pc + (8 if mutant == 'jal_link' else 4)) & MASK32)
            next_pc = (pc + signed(imm,21) + (4 if mutant == 'jal_target' else 0)) & MASK32
        else:
            raise ValueError(f'unsupported instruction {word:08X} at {pc:08X}')
        pcs.append(f'{pc:08X}')
        pc = next_pc
    else:
        raise ValueError('execution step bound exceeded')
    require(trap is not None, 'missing final trap')
    evidence = {'pcs':pcs, 'registers':{f'x{i}':f'{registers[i]:08X}' for i in range(8)},
                'ram_byte_10000000':f'{ram:02X}', 'output_values':[f'{x:02X}' for x in output_values],
                'output_transfers':len(output_values), 'input_values':[f'{x:02X}' for x in input_values],
                'input_transfers':len(input_values), 'ram_writes':ram_writes, 'ram_wait_edges':waits,
                'events':events, 'trap':trap}
    return evidence, {'buffer':buffer, 'bus_trace':bus_trace, 'registers':registers}


def verify():
    rom = load_rom()
    expected = json.loads((HERE/'expected-values.json').read_text(encoding='utf-8'))
    success, internals = simulate(rom)
    failed, fault_internals = simulate(rom,fault=True)
    fault = {'cause':failed['trap']['cause'],'pc':failed['trap']['pc'],
             'input_transfers':failed['input_transfers'],'output_transfers':failed['output_transfers'],
             'ram_byte_10000000':failed['ram_byte_10000000']}
    result = dict(success, fault=fault, bus_trace=internals['bus_trace'])
    require(result == expected, f'fixed oracle mismatch: {result}')
    require(internals['buffer'] is None, 'OUTPUT was not consumed')
    require(failed['pcs'] == ['00000000','00000004','00000008'], 'fault commits')
    require(failed['registers'] == {'x0':'00000000','x1':'20000000','x2':'10000000',
            'x3':'00000035','x4':'00000000','x5':'00000000','x6':'00000000','x7':'00000000'}, 'fault register state')
    require(fault_internals['buffer'] is None, 'fault changed device state')
    attempts = [entry for entry in internals['bus_trace'] if entry.get('address') == '10000000' and entry.get('operation') == 'write']
    require(len(attempts) == 3 and [e['ready'] for e in attempts] == [0,0,1], 'RAM wait/accept sequence')
    require(all({k:e[k] for k in ('address','operation','mask','data')} ==
                {'address':'10000000','operation':'write','mask':1,'data':'000000CA'} for e in attempts), 'RAM stable payload')
    mutant_expect = {'no_inversion':('output_values',['35']),
                     'write_during_stall':('ram_writes',3), 'jal_link':('registers','00000030')}
    for name,(field,bad) in mutant_expect.items():
        observed,_ = simulate(rom,mutant=name)
        actual = observed[field]['x7'] if name == 'jal_link' else observed[field]
        require(actual == bad and observed != success, f'mutant {name} survived')
    for name in ('jal_target','wrong_status'):
        try:
            simulate(rom,mutant=name)
        except ValueError:
            pass
        else:
            raise ValueError(f'mutant {name} survived')
    _, wrong_output = simulate(rom,mutant='output_not_consumed')
    require(wrong_output['buffer'] == 0xca, 'mutant output_not_consumed survived')
    _, unstable = simulate(rom,mutant='unstable_payload')
    altered = [e for e in unstable['bus_trace'] if e.get('phase') == 'stall' and e.get('data') == '00000000']
    require(len(altered) == 1, 'mutant unstable_payload survived')
    for bad in (-1,1<<32,True):
        try: uint(bad,MASK32,'test')
        except ValueError: continue
        raise ValueError('invalid binary input accepted')
    for bad in (-1,4096,True):
        try: signed(bad,12)
        except ValueError: continue
        raise ValueError('invalid immediate accepted')
    # Unsupported words must not silently execute as one of the supported instructions.
    bad_rom = dict(rom); bad_rom[0] = 0xffffffff
    try: simulate(bad_rom)
    except ValueError: pass
    else: raise ValueError('unsupported instruction accepted')
    return result


def main():
    require(sys.argv[1:] in ([], ['--json']), 'usage: check.py [--json]')
    evidence = verify()
    if sys.argv[1:] == ['--json']:
        print(json.dumps(evidence, separators=(',',':')))
    else:
        print('EX-128: fixed success and fault runs; 7 executed mutants, 7 invalid inputs: passed')


if __name__ == '__main__': main()
