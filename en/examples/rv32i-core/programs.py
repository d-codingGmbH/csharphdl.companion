"""Reproducible instruction stimuli. Expected state is never generated here."""
from pathlib import Path
import json


def i(op,rd,f3,rs1,imm):
    if not -2048<=imm<=4095:raise ValueError('I immediate')
    return ((imm&4095)<<20)|(rs1<<15)|(f3<<12)|(rd<<7)|op

def r(rd,rs1,rs2,f3,f7=0):return (f7<<25)|(rs2<<20)|(rs1<<15)|(f3<<12)|(rd<<7)|0x33

def s(rs1,rs2,f3,imm=0):return (((imm&4095)>>5)<<25)|(rs2<<20)|(rs1<<15)|(f3<<12)|((imm&31)<<7)|0x23

def b(rs1,rs2,f3,imm):
    if imm%2 or not -4096<=imm<=4094:raise ValueError('B offset')
    x=imm&8191
    return ((x>>12)<<31)|(((x>>5)&63)<<25)|(rs2<<20)|(rs1<<15)|(f3<<12)|(((x>>1)&15)<<8)|(((x>>11)&1)<<7)|0x63

def j(rd,imm):
    if imm%2 or not -(1<<20)<=imm<(1<<20):raise ValueError('J offset')
    x=imm&0x1fffff
    return ((x>>20)<<31)|(((x>>1)&1023)<<21)|(((x>>11)&1)<<20)|(((x>>12)&255)<<12)|(rd<<7)|0x6f

def li(rd,value):
    value&=0xffffffff;upper=((value+0x800)>>12)&0xfffff;low=(value&4095);low=low-4096 if low>=2048 else low
    return [(upper<<12)|(rd<<7)|0x37,i(0x13,rd,0,rd,low)]

EBREAK=0x00100073
NOP=0x13


def suite():
    cases=[{'name':'smoke-addi','program':[i(0x13,1,0,0,7),i(0x13,2,0,1,-3),EBREAK]},
           {'name':'book-program','program':[int(e['word'],16) for e in json.loads((Path(__file__).resolve().parents[1]/'lp02-program-trace/program.json').read_text())],'delay_pc':{0x20:2},'golden':True}]
    register_ops=[('ADD',0,0),('SUB',0,32),('SLL',1,0),('SLT',2,0),('SLTU',3,0),('XOR',4,0),('SRL',5,0),('SRA',5,32),('OR',6,0),('AND',7,0)]
    pairs=[(0,0),(0xffffffff,1),(0x80000000,0x7fffffff),(0x7fffffff,0xffffffff),(0x87654321,31),(0x80000001,32),(0xa5c369f0,33),(1,64)]
    for name,f3,f7 in register_ops:
        for n,(a,c) in enumerate(pairs):cases.append(dict(name=f'alu-{name}-{n}',program=li(1,a)+li(2,c)+[r(3,1,2,f3,f7),EBREAK],fetch_wait=n%3))
    for name,f3 in [('ADDI',0),('SLTI',2),('SLTIU',3),('XORI',4),('ORI',6),('ANDI',7)]:
        for n,(a,imm) in enumerate([(0,-1),(0x7fffffff,1),(0x80000000,-2048),(0xffffffff,2047)]):
            cases.append(dict(name=f'immediate-{name}-{n}',program=li(1,a)+[i(0x13,2,f3,1,imm),EBREAK]))
    for name,f3,base in [('SLLI',1,0),('SRLI',5,0),('SRAI',5,0x400)]:
        for shift in [0,1,31]:cases.append(dict(name=f'immediate-{name}-{shift}',program=li(1,0x80000001)+[i(0x13,2,f3,1,base+shift),EBREAK]))
    cases.extend([
        dict(name='upper-and-PC',program=[0x800000b7,0x12345117,EBREAK]),
        dict(name='JAL-link',program=[j(1,8),i(0x13,2,0,0,99),i(0x13,3,0,1,0),EBREAK]),
        dict(name='JALR-old-rd-source',program=[i(0x13,1,0,0,13),i(0x67,1,0,1,0),NOP,i(0x13,2,0,1,0),EBREAK]),
        dict(name='JALR-wrap',program=li(1,0xfffffffc)+[i(0x67,2,0,1,4)],stop_after=4),
        dict(name='JAL-bad-target',program=[j(1,2),EBREAK]),
        dict(name='JALR-bad-target',program=[i(0x13,1,0,0,6),i(0x67,1,0,1,0),EBREAK]),
        dict(name='jump-then-fetch-access',program=li(1,0x10000000)+[i(0x67,2,0,1,0),EBREAK]),
        dict(name='ECALL',program=[0x73]),
        dict(name='x0-ALU',program=li(0,0xdeadbeef)+[i(0x13,1,0,0,17),r(0,1,1,0),EBREAK]),
    ])
    for name,f3 in [('BEQ',0),('BNE',1),('BLT',4),('BGE',5),('BLTU',6),('BGEU',7)]:
        for n,(a,c) in enumerate([(0,0),(0,1),(0xffffffff,1),(0x80000000,0x7fffffff)]):
            cases.append(dict(name=f'branch-{name}-{n}',program=li(1,a)+li(2,c)+[b(1,2,f3,8),i(0x13,3,0,0,37),EBREAK]))
    cases.extend([dict(name='untaken-misaligned-target',program=[b(0,0,1,2),EBREAK]),dict(name='taken-misaligned-target',program=[b(0,0,0,2),EBREAK])])
    memory={0x10000000+n:value for n,value in enumerate([0xff,1,0x7f,0x80,0x91,0x7e,0xc3,0xa5])}
    for name,f3 in [('LB',0),('LH',1),('LW',2),('LBU',4),('LHU',5)]:
        for offset in range(4):cases.append(dict(name=f'load-{name}-lane{offset}',program=li(1,0x10000000)+[i(3,2,f3,1,offset),EBREAK],memory=memory,data_wait=offset%3,error_while_waiting=True))
    for name,f3 in [('SB',0),('SH',1),('SW',2)]:
        for offset in range(4):cases.append(dict(name=f'store-{name}-lane{offset}',program=li(1,0x10000000)+li(2,0xa5c37e91)+[s(1,2,f3,offset),i(3,3,2,1,0),EBREAK],memory=memory,data_wait=2))
    for address in [0,0xffff,0x10000,0x0fffffff,0x10010000,0xffffffff]:
        cases.append(dict(name=f'load-address-{address:08x}',program=li(1,address)+[i(3,0,2,1,0),EBREAK],memory=memory))
        cases.append(dict(name=f'store-address-{address:08x}',program=li(1,address)+[s(1,0,2),EBREAK],memory=memory))
    cases.extend([
        dict(name='data-error-byte',program=li(1,0x10000000)+[i(3,2,0,1,1),EBREAK],data_faults=[8],data_wait=2,memory=memory),
        dict(name='data-error-load',program=li(1,0x10000000)+[i(3,2,2,1,0),EBREAK],data_faults=[8],data_wait=2,memory=memory),
        dict(name='data-error-store',program=li(1,0x10000000)+[s(1,0,2),EBREAK],data_faults=[8],data_wait=2,memory=memory),
        dict(name='fetch-error-at-zero',program=[i(0x13,1,0,0,9),EBREAK],fetch_faults=[0],fetch_wait=2),
        dict(name='fetch-error-after-commit',program=[i(0x13,1,0,0,9),EBREAK],fetch_faults=[4],fetch_wait=1),
    ])
    for n,word in enumerate([0,0xffffffff,0x02000033,0x02001013,0x00001067,0x00002063,0x00003003,0x00003023,0x00200073,0x0000100f,0x0010009b,0x30101073]):
        cases.append(dict(name=f'illegal-{n}',program=[i(0x13,1,0,0,7),word,EBREAK]))
    for word in [0x0000000f,0x0330000f,0x8330000f,0xfabf8f8f]:
        # The final word deliberately has nonzero ignored rs1/rd and reserved fm.
        word=(word&~0x7000) # FENCE funct3=000
        cases.append(dict(name=f'FENCE-{word:08x}',program=li(1,0x10000000)+[i(0x13,2,0,0,42),s(1,2,2),word,i(3,3,2,1,0),EBREAK],data_wait=2))
    # Real peripheral exercise: input, status, output to x0, then status empty.
    cases.append(dict(name='MMIO-output-x0',program=li(1,0x20000000)+[i(0x13,2,0,0,0x35),s(1,2,0,4),i(3,3,2,1,0),i(3,0,4,1,8),i(3,4,2,1,0),EBREAK],data_wait=2))
    for name,word in [('input-read',i(3,2,2,1,4)),('status-write',s(1,0,2,0)),('output-write',s(1,0,0,8)),('status-subword',i(3,2,0,1,0)),('unaligned-before-MMIO',i(3,2,2,1,1))]:
        cases.append(dict(name='MMIO-error-'+name,program=li(1,0x20000000)+[word,EBREAK]))
    cases.append(dict(name='MMIO-response-error',program=li(1,0x20000000)+[i(0x13,2,0,0,1),s(1,2,0,4),EBREAK],data_faults=[12],data_wait=2))
    cases.append(dict(name='EVENTS-set-clear',program=li(1,0x2000000c)+[i(3,2,2,1,0),i(0x13,3,0,0,1),s(1,3,0),i(3,4,2,1,0),EBREAK],events=[2]))
    cases.append(dict(name='EVENTS-set-wins',program=li(1,0x2000000c)+[i(0x13,3,0,0,1),s(1,3,0),i(3,4,2,1,0),EBREAK],event_on_clear=True))
    for offset in [0,1,2,3]:cases.append(dict(name=f'EVENTS-lane-{offset}',program=li(1,0x2000000c)+[i(0x13,3,0,0,1),s(1,3,0,offset),i(3,4,4,1,offset),i(3,5,2,1,0),EBREAK],events=[2]))
    cases.append(dict(name='FENCE-memory-to-device',program=li(1,0x10000000)+li(2,0x20000000)+[i(0x13,3,0,0,0x35),s(1,3,0),0x0140000f,s(2,3,0,4),i(3,4,4,2,8),EBREAK],data_wait=2))
    reset_program=[i(0x13,1,0,0,7)]+li(2,0x10000000)+[s(2,1,2),EBREAK]
    for phase in range(7):cases.append(dict(name=f'reset-phase-{phase}',program=reset_program,reset_phase=phase,reset_after=1,data_wait=2,fetch_wait=1))
    cases.extend([
        dict(name='backward-branch-loop',program=[i(0x13,1,0,0,3),i(0x13,1,0,1,-1),b(1,0,1,-4),EBREAK]),
        dict(name='negative-JAL',program=[j(0,8),EBREAK,j(2,-4)]),
        dict(name='negative-JALR',program=[i(0x13,1,0,0,16),i(0x67,2,0,1,-4),NOP,EBREAK]),
        dict(name='negative-memory-offset',program=li(1,0x10000004)+li(2,0xa5)+[s(1,2,0,-1),i(3,3,4,1,-1),EBREAK]),
        dict(name='canonical-NOP',program=[NOP,EBREAK]),
    ])
    import random
    random_source=random.Random(0x52563332)
    for number in range(8):
        program=[]
        for reg in range(1,6):program+=li(reg,random_source.getrandbits(32))
        for _ in range(24):
            rd,rs1,rs2=[random_source.randrange(32) for _ in range(3)]
            if random_source.randrange(2):
                _,f3,f7=random_source.choice(register_ops);program.append(r(rd,rs1,rs2,f3,f7))
            else:
                f3=random_source.choice([0,2,3,4,6,7]);program.append(i(0x13,rd,f3,rs1,random_source.randrange(-2048,2048)))
        cases.append(dict(name=f'seeded-register-program-{number}',program=program+[EBREAK],fetch_wait=number%3))
    return cases
