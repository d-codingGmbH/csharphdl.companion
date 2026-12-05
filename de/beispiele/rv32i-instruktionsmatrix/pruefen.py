#!/usr/bin/env python3
"""EX-114: validate a planned ISA inventory; this is not an ISA implementation."""
import copy
import json
from pathlib import Path

# Independently fixed against the ratified RV32I 2.1 specification. B/J are
# immediate variants of S/U, and FENCE/SYSTEM use I-format fields.
EXPECTED = {
    'upper': ('U', 'upper-pc', 'LUI AUIPC'),
    'jump-immediate': ('J', 'control-alignment', 'JAL'),
    'jump-register': ('I', 'control-alignment', 'JALR'),
    'branch': ('B', 'control-alignment', 'BEQ BNE BLT BGE BLTU BGEU'),
    'load': ('I', 'memory-access', 'LB LH LW LBU LHU'),
    'store': ('S', 'memory-access', 'SB SH SW'),
    'alu-immediate': ('I', 'alu-boundary', 'ADDI SLTI SLTIU XORI ORI ANDI'),
    'shift-immediate': ('I', 'shift-boundary', 'SLLI SRLI SRAI'),
    'alu-register': ('R', 'alu-boundary', 'ADD SUB SLT SLTU XOR OR AND'),
    'shift-register': ('R', 'shift-boundary', 'SLL SRL SRA'),
    'fence': ('I', 'ordering', 'FENCE'),
    'system': ('I', 'requested-trap', 'ECALL EBREAK'),
}
# Fixed independently of the input document, selected boundary conclusions.
PINNED = {
 'arithmetic-wrap': {'x3':'00000000','pc_delta':4},
 'signed-compare': {'x3':'00000001','pc_delta':4},
 'unsigned-compare': {'x3':'00000000','pc_delta':4},
 'sltiu-sign-extension': {'x3':'00000001','pc_delta':4},
 'register-shift-32': {'x3':'00000001','pc_delta':4},
 'register-shift-33': {'x3':'00000002','pc_delta':4},
 'shift-imm-31': {'x3':'FFFFFFFF','pc_delta':4},
 'branch-not-taken-misaligned-target': {'pc':'00000004','trap':'none'},
 'branch-taken-misaligned-target': {'trap':'instruction-address-misaligned','trap_pc':'00000000'},
 'jalr-clear-low-bit': {'pc':'00000004','x3':'00000004','trap':'none'},
 'jalr-still-misaligned': {'trap':'instruction-address-misaligned','trap_pc':'00000000','x3':'12345678'},
 'load-x0-access-fault': {'trap':'load-access-fault','trap_pc':'00000000','x0':'00000000'},
 'unaligned-load': {'trap':'load-address-misaligned','trap_pc':'00000000','x3':'12345678'},
 'nop': {'pc':'00000004','x0':'00000000'},
 'requested-ecall': {'trap':'environment-call','trap_pc':'00000000'},
 'fence-tso': {'ordering':'at-least-RW-before-RW','trap':'none'},
 'fence-reserved-mode': {'ordering':'at-least-RW-before-RW','trap':'none','ignored':['rs1','rd']},
 'illegal-insn': {'trap':'illegal-instruction','trap_pc':'00000000'},
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def validate(d):
    require(d.get('schema') == 'EX-114-v1' and d.get('isa') == 'RV32I 2.1', 'version')
    require(d.get('source') == 'https://docs.riscv.org/reference/isa/v20250508/unpriv/rv32.html', 'source')
    require(d.get('source_release') == '20250508' and d.get('status') == 'planned', 'provenance/status')
    rows=d.get('family_matrix')
    require(isinstance(rows,list) and len(rows)==40, 'matrix must contain 40 entries')
    expected_names={n for _,_,names in EXPECTED.values() for n in names.split()}
    actual_names=[row.get('mnemonic') for row in rows]
    require(len(set(actual_names))==40 and set(actual_names)==expected_names, 'mnemonic set')
    categories=d.get('test_categories')
    expected_categories={v[1] for v in EXPECTED.values()}
    require(isinstance(categories,dict) and set(categories)==expected_categories and all(isinstance(x,str) and x.strip() for x in categories.values()), 'categories')
    for row in rows:
        require(set(row)=={'mnemonic','family','format','test_category','status'}, 'row schema')
        require(row.get('family') in EXPECTED, 'family')
        fmt,category,names=EXPECTED[row['family']]
        require(row['mnemonic'] in names.split() and row['format']==fmt and row['test_category']==category and row['status']=='planned','row classification')
    vectors=d.get('boundary_vectors')
    require(isinstance(vectors,dict) and set(vectors)==set(PINNED), 'vector set')
    for name,expected in PINNED.items():
        v=vectors[name]
        require(set(v)=={'instruction','inputs','expected'} and isinstance(v['instruction'],str) and v['instruction'] and isinstance(v['inputs'],dict) and v['inputs'], 'vector schema '+name)
        require(v['expected']==expected, 'pinned result '+name)
    # Verify selected inputs independently too: a right answer attached to a
    # changed stimulus is not the same test.
    pinned_inputs={
      'arithmetic-wrap': {'x1':'FFFFFFFF','x2':'00000001'},
      'signed-compare': {'x1':'FFFFFFFF','x2':'00000001'},
      'unsigned-compare': {'x1':'FFFFFFFF','x2':'00000001'},
      'sltiu-sign-extension': {'x1':'00000001'},
      'shift-imm-31': {'x1':'80000000'},
      'jalr-clear-low-bit': {'pc':'00000000','x1':'00000004'},
      'unaligned-load': {'pc':'00000000','x1':'10000002','x3':'12345678'},
      'nop': {'pc':'00000000'},
      'requested-ecall': {'pc':'00000000'},
      'illegal-insn': {'pc':'00000000'},
      'register-shift-32': {'x1':'00000001','x2':'00000020'},
      'register-shift-33': {'x1':'00000001','x2':'00000021'},
      'branch-not-taken-misaligned-target': {'pc':'00000000','x1':'00000001','x2':'00000002'},
      'branch-taken-misaligned-target': {'pc':'00000000','x1':'00000001','x2':'00000001'},
      'jalr-still-misaligned': {'pc':'00000000','x1':'00000006','x3':'12345678'},
      'load-x0-access-fault': {'pc':'00000000','x1':'10010000'},
      'fence-tso': {'fm':'1000','pred':'RW','succ':'RW','rs1':0,'rd':0},
      'fence-reserved-mode': {'fm':'0010','pred':'RW','succ':'RW','rs1':1,'rd':1},
    }
    require(set(pinned_inputs)==set(PINNED), 'input fixture coverage')
    instructions={
      'arithmetic-wrap':'ADD x3,x1,x2', 'signed-compare':'SLT x3,x1,x2',
      'unsigned-compare':'SLTU x3,x1,x2', 'sltiu-sign-extension':'SLTIU x3,x1,-1',
      'register-shift-32':'SLL x3,x1,x2', 'register-shift-33':'SLL x3,x1,x2',
      'shift-imm-31':'SRAI x3,x1,31', 'branch-not-taken-misaligned-target':'BEQ x1,x2,+2',
      'branch-taken-misaligned-target':'BEQ x1,x2,+2', 'jalr-clear-low-bit':'JALR x3,1(x1)',
      'jalr-still-misaligned':'JALR x3,1(x1)', 'load-x0-access-fault':'LW x0,0(x1)',
      'unaligned-load':'LW x3,0(x1)', 'nop':'ADDI x0,x0,0', 'requested-ecall':'ECALL',
      'fence-tso':'FENCE.TSO', 'fence-reserved-mode':'FENCE', 'illegal-insn':'00000000',
    }
    require(set(instructions)==set(PINNED), 'instruction fixture coverage')
    for name,expected in pinned_inputs.items():
        require(vectors[name]['inputs']==expected and vectors[name]['instruction']==instructions[name], 'pinned stimulus '+name)

def mutations(d):
    cases=[]
    x=copy.deepcopy(d); x['family_matrix'].pop(); cases.append(('missing instruction',x))
    x=copy.deepcopy(d); x['family_matrix'][0]=copy.deepcopy(x['family_matrix'][1]); cases.append(('duplicate instruction',x))
    x=copy.deepcopy(d); x['family_matrix'][0]['mnemonic']='MUL'; cases.append(('extension added',x))
    x=copy.deepcopy(d); x['family_matrix'][0]['format']='R'; cases.append(('wrong format',x))
    x=copy.deepcopy(d); x['family_matrix'][0]['status']='passed'; cases.append(('unearned status',x))
    x=copy.deepcopy(d); x['boundary_vectors']['register-shift-32']['expected']['x3']='00000000'; cases.append(('wrong shift',x))
    x=copy.deepcopy(d); x['boundary_vectors']['load-x0-access-fault']['expected']['trap']='none'; cases.append(('lost x0 fault',x))
    x=copy.deepcopy(d); x['boundary_vectors']['fence-reserved-mode']['expected']['trap']='illegal-instruction'; cases.append(('reserved FENCE trapped',x))
    x=copy.deepcopy(d); x['boundary_vectors']['branch-not-taken-misaligned-target']['expected']['trap']='instruction-address-misaligned'; cases.append(('untaken branch traps',x))
    x=copy.deepcopy(d); x['boundary_vectors']['register-shift-32']['inputs']['x2']='00000021'; cases.append(('changed stimulus',x))
    x=copy.deepcopy(d); x['boundary_vectors']['nop']['instruction']='ADDI x1,x0,0'; cases.append(('changed instruction',x))
    for name,mutated in cases:
        try:
            validate(mutated)
        except (ValueError,KeyError,TypeError):
            continue
        raise RuntimeError('mutation not detected: '+name)
    return len(cases)

if __name__=='__main__':
    data=json.loads((Path(__file__).parent/'matrix.json').read_text(encoding='utf-8'))
    validate(data)
    count=mutations(data)
    print(f'EX-114: 40 planned instructions, {len(PINNED)} pinned planned boundary vectors, {count} detected mutations; no ISA execution')
