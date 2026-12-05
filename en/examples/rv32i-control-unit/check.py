#!/usr/bin/env python3
"""EX-120 finite-word, clock-edge teaching model, not an ISA/HDL simulator."""
import json
from pathlib import Path

MASK=0xffffffff

class InvalidInput(ValueError):
    pass


def uint(value, maximum, label):
    if type(value) is not int or not 0 <= value <= maximum:
        raise InvalidInput(label)
    return value

# Explicit word-to-semantics fixtures; this is not a general instruction decoder.
WORDS={
    0x00000013: ('NOP',),
    0x00208163: ('BEQ',1,2,2),
    0x00208263: ('BEQ',1,2,4),
    0xfe208ee3: ('BEQ',1,2,-4),
    0x008000ef: ('JAL',1,8),
    0x002000ef: ('JAL',1,2),
    0x0040006f: ('JAL',0,4),
    0x001180e7: ('JALR',1,3,1),
    0x00118067: ('JALR',0,3,1),
    0xfff180e7: ('JALR',1,3,-1),
}

class Machine:
    def __init__(self, initial=None, fault=None):
        initial=initial or {}
        if set(initial)-{'pc','x1','x2','x3'}: raise InvalidInput('initial fields')
        self.state='FETCH'; self.pc=uint(initial.get('pc',0),MASK,'PC')
        if self.pc & 3: raise InvalidInput('initial PC alignment')
        self.reg=[0]*32
        for i in (1,2,3): self.reg[i]=uint(initial.get('x'+str(i),0),MASK,'register')
        self.word=None; self.pending=None; self.trap=None; self.fault=fault

    def snapshot(self):
        return {'state':self.state,'pc':self.pc,'x0':0,'x1':self.reg[1],
                'x2':self.reg[2],'x3':self.reg[3], 'word':self.word,
                'pending':None if self.pending is None else self.pending.copy(),
                'trap':None if self.trap is None else self.trap.copy()}

    def edge(self, reset=False, ready=False, word=None, fetch_fault=False):
        if type(reset) is not bool or type(ready) is not bool or type(fetch_fault) is not bool:
            raise InvalidInput('controls must be booleans')
        if word is not None: uint(word,MASK,'word')
        if reset:
            self.state='FETCH'; self.pc=0; self.reg=[0]*32
            self.word=None; self.pending=None; self.trap=None
            return
        if self.state=='TRAP': return
        if self.state=='FETCH':
            if not ready:
                if self.fault=='advance_on_wait': self.pc=(self.pc+4)&MASK
                if self.fault=='latch_on_wait' and word is not None: self.word=word
                return
            if fetch_fault:
                fault_pc=(self.pc-4)&MASK if self.fault=='fetch_trap_old_pc' else self.pc
                self.state='TRAP'; self.trap={'cause':'instruction-access-fault','pc':fault_pc,'address':self.pc}
                return
            if word not in WORDS: raise InvalidInput('word is outside bounded example')
            self.word=word; self.state='DECODE'; return
        if self.state=='DECODE':
            self.state='EXECUTE'; return
        if self.state=='EXECUTE':
            item=WORDS[self.word]; kind=item[0]; pc=self.pc
            nextpc=(pc+4)&MASK; rd=None; link=None; check_target=False
            if kind=='BEQ':
                _,r1,r2,imm=item
                taken=self.reg[r1]==self.reg[r2]
                if taken:
                    base=(pc+4)&MASK if self.fault=='branch_uses_next_pc' else pc
                    nextpc=(base+imm)&MASK
                    check_target=True
                elif self.fault=='check_untaken_branch':
                    check_target=True; nextpc=(pc+imm)&MASK
            elif kind=='JAL':
                _,rd,imm=item; nextpc=(pc+imm)&MASK; link=(pc+4)&MASK; check_target=True
            elif kind=='JALR':
                _,rd,rs1,imm=item
                raw=(self.reg[rs1]+imm)&MASK
                nextpc=raw & (0xfffffffc if self.fault=='jalr_clears_two_bits' else 0xfffffffe)
                link=(pc+4)&MASK; check_target=True
            if self.fault=='early_link' and rd is not None and rd!=0: self.reg[rd]=link
            if check_target and nextpc & 3:
                if self.fault=='link_on_trap' and rd is not None and rd!=0: self.reg[rd]=link
                self.state='TRAP'; self.trap={'cause':'instruction-address-misaligned','pc':pc,'address':nextpc}
                return
            self.pending={'next_pc':nextpc,'rd':rd,'link':link}
            self.state='COMMIT'; return
        if self.state=='COMMIT':
            p=self.pending
            if p['rd'] is not None and p['rd']!=0: self.reg[p['rd']]=p['link']
            self.pc=p['next_pc']; self.pending=None; self.word=None; self.state='FETCH'; return
        raise RuntimeError('unknown state')


def run(case,fault=None):
    machine=Machine(case.get('initial'),fault)
    trace=[machine.snapshot()]
    for step in case['edges']:
        machine.edge(**step)
        trace.append(machine.snapshot())
    return trace


def require(condition,message):
    if not condition: raise RuntimeError(message)


def main():
    data=json.loads(Path(__file__).with_name('expected-values.json').read_text(encoding='utf8'))
    cases={c['name']:c for c in data['cases']}
    require(len(cases)==len(data['cases']),'duplicate case')
    for name,case in cases.items():
        actual=run(case)
        require(actual==case['expected'],f'{name}: trace mismatch: {actual!r}')
    for mutation in data['mutations']:
        case=cases[mutation['case']]; actual=run(case,mutation['fault'])
        require(actual[mutation['index']]==mutation['wrong'] and actual!=case['expected'], f'mutation failed: {mutation}')
    invalid=[lambda:Machine({'pc':2}),lambda:Machine({'pc':-4}),lambda:Machine({'x1':'X'}),
             lambda:Machine({'x2':True}),lambda:Machine({'x3':0x100000000}),lambda:Machine({'x4':1}),
             lambda:Machine().edge(reset=1),lambda:Machine().edge(ready='X'),
             lambda:Machine().edge(ready=True,word=True),lambda:Machine().edge(ready=True,word=-1),
             lambda:Machine().edge(ready=True,word=0x100000000),lambda:Machine().edge(ready=True,word=0),
             lambda:Machine().edge(ready=True,word=None),lambda:Machine().edge(fetch_fault='X')]
    for i,fn in enumerate(invalid):
        try: fn()
        except InvalidInput: continue
        raise RuntimeError(f'invalid input accepted: {i}')
    print(f"EX-120: {len(cases)} fixed edge traces, {len(data['mutations'])} killed mutations, {len(invalid)} invalid inputs rejected; bounded host FSM")

if __name__=='__main__': main()
