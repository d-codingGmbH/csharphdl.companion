#!/usr/bin/env python3
"""EX-118: bounded RV32I base decoder host model, never an HDL or ISA run."""
import json
from pathlib import Path

class InvalidInput(ValueError):
    pass


def sext(x, width):
    return x - (1 << width) if x & (1 << (width - 1)) else x


def decode(word, fault=None):
    if type(word) is not int or not 0 <= word <= 0xffffffff:
        raise InvalidInput('instruction must be a concrete 32-bit integer')
    op = word & 0x7f
    rd = (word >> 7) & 31
    f3 = (word >> 12) & 7
    rs1 = (word >> 15) & 31
    rs2 = (word >> 20) & 31
    f7 = (word >> 25) & 127
    base = {'word': word, 'status': 'modeled'}
    def insn(name, form, **fields):
        out = dict(base, mnemonic=name, format=form, **fields)
        if fault == 'ignore_hint_classification':
            return out
        if name == 'ADDI' and rd == 0 and rs1 == 0 and fields.get('imm') == 0:
            out['classification'] = 'NOP'
        elif rd == 0 and name in {'LUI','AUIPC','ADD','SUB','SLL','SLT','SLTU','XOR','SRL','SRA','OR','AND','ADDI','SLTI','SLTIU','XORI','ORI','ANDI','SLLI','SRLI','SRAI'}:
            out['classification'] = 'HINT'
        return out
    def bad(reason='reserved-or-invalid'):
        return dict(base, status='illegal', reason=reason, eei_action='illegal-instruction-trap')
    def unsupported(reason):
        return dict(base, status='unsupported', reason=reason, eei_action='illegal-instruction-trap')

    if op in (0x37, 0x17):
        return insn('LUI' if op == 0x37 else 'AUIPC', 'U', rd=rd, imm=word & 0xfffff000)
    if op == 0x6f:
        imm = (((word >> 31) & 1) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
        if fault == 'j_sign_ignored': imm = imm & 0xfffff
        return insn('JAL', 'J', rd=rd, imm=sext(imm, 21))
    if op == 0x67:
        if f3 != 0: return bad()
        return insn('JALR', 'I', rd=rd, rs1=rs1, imm=sext(word >> 20,12))
    if op == 0x63:
        names = {0:'BEQ',1:'BNE',4:'BLT',5:'BGE',6:'BLTU',7:'BGEU'}
        if f3 not in names: return bad()
        imm = (((word >> 31) & 1) << 12) | (((word >> 7) & 1) << 11) | (((word >> 25) & 63) << 5) | (((word >> 8) & 15) << 1)
        if fault == 'b_swap_11_12':
            imm = (imm & ~0x1800) | ((imm & 0x800) << 1) | ((imm & 0x1000) >> 1)
        return insn(names[f3], 'B', rs1=rs1, rs2=rs2, imm=sext(imm,13))
    if op == 0x03:
        names = {0:'LB',1:'LH',2:'LW',4:'LBU',5:'LHU'}
        if f3 not in names: return bad()
        return insn(names[f3], 'I', rd=rd, rs1=rs1, imm=sext(word >> 20,12))
    if op == 0x23:
        names = {0:'SB',1:'SH',2:'SW'}
        if f3 not in names: return bad()
        imm = (((word >> 25) & 127) << 5) | ((word >> 7) & 31)
        if fault == 's_omit_low': imm &= ~31
        return insn(names[f3], 'S', rs1=rs1, rs2=rs2, imm=sext(imm,12))
    if op == 0x13:
        normal = {0:'ADDI',2:'SLTI',3:'SLTIU',4:'XORI',6:'ORI',7:'ANDI'}
        if f3 in normal:
            imm = word >> 20
            if fault != 'i_zeroextend': imm = sext(imm,12)
            return insn(normal[f3], 'I', rd=rd, rs1=rs1, imm=imm)
        if f3 == 1:
            if f7 != 0 and fault != 'ignore_shift_funct7': return bad()
            return insn('SLLI','I',rd=rd,rs1=rs1,shamt=rs2,funct7=f7)
        if f3 == 5:
            if f7 not in (0, 0x20) and fault != 'ignore_shift_funct7': return bad()
            return insn('SRAI' if (f7 & 0x20 and fault != 'ignore_shift30') else 'SRLI', 'I', rd=rd,rs1=rs1,shamt=rs2,funct7=f7)
        return bad()
    if op == 0x33:
        names = {(0,0):'ADD',(0,0x20):'SUB',(1,0):'SLL',(2,0):'SLT',(3,0):'SLTU',(4,0):'XOR',(5,0):'SRL',(5,0x20):'SRA',(6,0):'OR',(7,0):'AND'}
        if f7 == 1: return unsupported('M-extension')
        key = (f3, f7)
        if key not in names: return bad()
        name = names[key]
        if fault == 'ignore_reg_shift30' and name == 'SRA': name = 'SRL'
        return insn(name,'R',rd=rd,rs1=rs1,rs2=rs2,funct3=f3,funct7=f7)
    if op == 0x0f:
        if f3 == 1: return unsupported('Zifencei')
        if f3 != 0: return bad()
        fm = (word >> 28) & 15
        pred = (word >> 24) & 15
        succ = (word >> 20) & 15
        if fault == 'trap_reserved_fence' and fm not in (0,8): return bad()
        return insn('FENCE', 'I', fm=fm, pred=pred, succ=succ, ignored_rs1=rs1, ignored_rd=rd,
                    effective='FENCE.RW.RW' if fm == 8 and ((pred == 3 and succ == 3) or fault == 'all_fm8_tso') else 'FENCE.fm0')
    if op == 0x73:
        if word == 0x00000073: return insn('ECALL','I')
        if word == 0x00100073: return insn('EBREAK','I')
        if f3 in (1,2,3,5,6,7): return unsupported('Zicsr')
        return bad()
    if word == 0 or word == 0xffffffff:
        return bad('explicitly-illegal')
    # The RISC-V standard leaves most reserved words unspecified. LP-02
    # chooses an illegal-instruction trap for unknown/unsupported encodings.
    return bad()


def require(condition, message):
    if not condition: raise RuntimeError(message)


def main():
    d=json.loads(Path(__file__).with_name('expected-values.json').read_text(encoding='utf-8'))
    cases={x['name']: x for x in d['cases']}
    require(len(cases)==len(d['cases']), 'duplicate case')
    for name, case in cases.items():
        actual=decode(case['word'])
        require(actual==case['expected'], f'{name}: {actual} != {case["expected"]}')
    for mutant in d['mutations']:
        case=cases[mutant['case']]
        actual=decode(case['word'],mutant['fault'])
        require(actual==mutant['wrong'] and actual!=case['expected'], f'mutant mismatch: {mutant} actual={actual}')
    invalid=[None, True, False, -1, 0x100000000, 'X', 'Z', 3.5]
    for value in invalid:
        try: decode(value)
        except InvalidInput: continue
        raise RuntimeError(f'invalid input accepted: {value!r}')
    print(f'EX-118: {len(cases)} fixed words, {len(d["mutations"])} killed mutations, {len(invalid)} rejected inputs; host decode only')

if __name__=='__main__': main()
