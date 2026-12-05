"""Independent architectural oracle; imports no hardware, transport, or DUT decoder."""
from pathlib import Path
import importlib.util

_spec=importlib.util.spec_from_file_location('book_independent_isa',Path(__file__).resolve().parents[1]/'rv32i-isa-reference/isa_reference.py')
_isa=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_isa)
MASK32=0xffffffff
TRAP_CODES={'instruction-address-misaligned':1,'instruction-access-fault':2,'illegal-instruction':3,
            'breakpoint':4,'load-address-misaligned':5,'load-access-fault':6,
            'store-address-misaligned':7,'store-access-fault':8,'environment-call':9}

def signed(value,width):
    return value-(1<<width) if value&(1<<(width-1)) else value


def mnemonic(word):
    opcode=word&127;f3=(word>>12)&7;f7=word>>25
    if word==0x73:return 'ECALL'
    if word==0x100073:return 'EBREAK'
    if opcode in {0x37,0x17,0x6f,0x67}:return {0x37:'LUI',0x17:'AUIPC',0x6f:'JAL',0x67:'JALR'}[opcode]
    if opcode==0x63:return {0:'BEQ',1:'BNE',4:'BLT',5:'BGE',6:'BLTU',7:'BGEU'}.get(f3,'illegal')
    if opcode==3:return {0:'LB',1:'LH',2:'LW',4:'LBU',5:'LHU'}.get(f3,'illegal')
    if opcode==0x23:return {0:'SB',1:'SH',2:'SW'}.get(f3,'illegal')
    if opcode==0x13:return {0:'ADDI',2:'SLTI',3:'SLTIU',4:'XORI',6:'ORI',7:'ANDI',1:'SLLI',5:'SRAI' if f7==32 else 'SRLI'}.get(f3,'illegal')
    if opcode==0x33:return {0:'SUB' if f7==32 else 'ADD',1:'SLL',2:'SLT',3:'SLTU',4:'XOR',5:'SRA' if f7==32 else 'SRL',6:'OR',7:'AND'}.get(f3,'illegal')
    if opcode==0x0f and f3==0:return 'FENCE'
    return 'illegal'


class Device:
    """MMIO-1 reference, updated only at actual clock boundaries."""
    def __init__(self):self.armed=False;self.pending=False;self.data=0;self.sticky=0;self.inputs=[];self.outputs=[]
    def permitted(self,address,write,mask):
        if address==0x20000000:return not write and mask==15
        if address==0x20000004:return write and mask in (1,15)
        if address==0x20000008:return not write and mask in (1,15)
        return address==0x2000000c and mask in (1,2,4,8,3,12,15)
    def read(self,address,mask):
        if address==0x20000000:return 2 if self.pending else 1
        if address==0x20000008:return self.data
        return self.sticky if address==0x2000000c and mask&1 else 0
    def edge(self,*,reset,valid,accepted,error,address,write,mask,data,event):
        if reset:
            self.armed=False;self.pending=False;self.sticky=0;return
        clear=False
        if accepted:
            self.armed=False
            if not error:
                if address==0x20000004 and write:
                    self.inputs.append(data&255);self.pending=True;self.data=255-(data&255)
                elif address==0x20000008 and not write:
                    self.outputs.append(self.data);self.pending=False
                elif address==0x2000000c and write and mask&1 and data&1:clear=True
        elif not valid:self.armed=True
        self.sticky=1 if event else 0 if clear else self.sticky


class Reference:
    def __init__(self,case):
        self.case=case;self.rom={i*4:word for i,word in enumerate(case['program'])}
        self.memory={i*4+j:(word>>(8*j))&255 for i,word in enumerate(case['program']) for j in range(4)}
        self.memory.update(case.get('memory',{}));self.device=Device();self.pc=0;self.registers=[0]*32
        self.commits=[];self.instructions=[];self.memory_writes=0
    def reset(self):self.pc=0;self.registers=[0]*32
    def word(self,address):return sum(self.memory.get(address+i,0)<<(8*i) for i in range(4))
    def plan(self):
        pc=self.pc;word=self.rom.get(pc,0)
        event={'pc':pc,'next_pc':(pc+4)&MASK32,'rd':None,'memory':None,'mmio':None,'trap':None}
        plan={'word':word,'event':event,'request':None,'accepted':0,'name':mnemonic(word),'load':False}
        def trap(cause,address=None):
            event.update(next_pc=pc,rd=None,trap={'cause':cause,'address':address});return plan
        if pc&3:return trap('instruction-address-misaligned',pc)
        if not 0<=pc<=0xfffc or pc in self.case.get('fetch_faults',[]):return trap('instruction-access-fault',pc)
        opcode=word&127;f3=(word>>12)&7;r1=(word>>15)&31;r2=(word>>20)&31;rd=(word>>7)&31
        load=opcode==3 and f3 in (0,1,2,4,5);store=opcode==0x23 and f3 in (0,1,2)
        if not (load or store):
            plan['event']=_isa.execute(word,pc,list(self.registers),dict(self.memory));return plan
        encoded=word>>20 if load else ((word>>25)<<5)|((word>>7)&31)
        address=(self.registers[r1]+signed(encoded,12))&MASK32
        size={0:1,1:2,2:4,4:1,5:2}[f3];end=address+size-1;operation='load' if load else 'store'
        if address%size:return trap(operation+'-address-misaligned',address)
        region=('rom' if 0<=address<=end<=0xffff else 'ram' if 0x10000000<=address<=end<=0x1000ffff else 'device' if 0x20000000<=address<=end<=0x2000000f else None)
        if region is None or (store and region=='rom'):return trap(operation+'-access-fault',address)
        lane=address&3;mask=((1<<size)-1)<<lane;data=(self.registers[r2]% (1<<(size*8)))<<(8*lane)
        request={'address':address&~3,'effective':address,'write':store,'mask':mask,'data':data if store else None,'region':region}
        plan.update(request=request,load=load,size=size,signed=f3 in (0,1),destination=rd)
        failed=(region=='device' and not self.device.permitted(request['address'],store,mask)) or pc in self.case.get('data_faults',[])
        if failed:trap(operation+'-access-fault',address)
        return plan
    def accept(self,plan,raw):
        plan['accepted']+=1
        if plan['accepted']!=1:raise ValueError('one instruction accepted more than once')
        if plan['event']['trap'] is not None:return
        request=plan['request']
        if request['write']:
            if request['region']!='device':
                for lane in range(4):
                    if request['mask']&(1<<lane):self.memory[request['address']+lane]=(request['data']>>(8*lane))&255
                self.memory_writes+=1
        elif plan['destination']:
            value=(raw>>(8*(request['effective']&3)))% (1<<(8*plan['size']))
            if plan['signed']:value=signed(value,8*plan['size'])
            plan['event']['rd']=[plan['destination'],value&MASK32]
    def commit(self,plan):
        event=plan['event']
        if event['trap']:raise ValueError('faulting instruction retired')
        if plan['request'] and plan['accepted']!=1:raise ValueError('memory instruction retired without one acceptance')
        if event['rd']:
            rd,value=event['rd'];self.registers[rd]=value
        self.pc=event['next_pc'];self.commits.append(event['pc']);self.instructions.append(plan['name'])
