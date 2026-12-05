"""Independent, bounded RV32I single-instruction semantic reference, EX-130."""
MASK = 0xffffffff

class UnsupportedModelCase(Exception):
    """A legal, recognized profile case outside this reference's scope."""

def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def execute(word, pc, registers, memory=None, output=0xca):
    """Return one retirement or trap event; inputs are never mutated."""
    if type(word) is not int or not 0 <= word <= MASK or type(pc) is not int or not 0 <= pc <= MASK or pc % 4:
        raise ValueError('word/PC')
    if not isinstance(registers, list) or len(registers) != 32 or any(type(x) is not int or not 0 <= x <= MASK for x in registers) or registers[0] != 0:
        raise ValueError('registers')
    memory = {} if memory is None else memory
    if not isinstance(memory, dict) or any(type(k) is not int or not 0 <= k <= MASK or type(v) is not int or not 0 <= v <= 255 for k, v in memory.items()):
        raise ValueError('memory')
    if type(output) is not int or not 0 <= output <= 255:
        raise ValueError('output')
    op=word & 127; rd=(word>>7)&31; f3=(word>>12)&7; r1=(word>>15)&31; r2=(word>>20)&31; f7=(word>>25)&127
    a=registers[r1]; b=registers[r2]; imm=sign(word>>20,12)
    event={'pc':pc,'next_pc':(pc+4)&MASK,'rd':None,'memory':None,'mmio':None,'trap':None}
    def trap(cause, address=None):
        event.update(next_pc=pc,rd=None,memory=None,mmio=None,trap={'cause':cause,'address':address})
        return event
    def write(value):
        if rd: event['rd']=[rd,value & MASK]
    def target(value):
        value &= MASK
        if value & 3: return False
        event['next_pc']=value
        return True
    if op==0x37: write(word & 0xfffff000)
    elif op==0x17: write(pc+(word & 0xfffff000))
    elif op==0x6f:
        offset=sign(((word>>31)&1)<<20 | ((word>>12)&255)<<12 | ((word>>20)&1)<<11 | ((word>>21)&1023)<<1,21)
        if not target(pc+offset): return trap('instruction-address-misaligned',(pc+offset)&MASK)
        write(pc+4)
    elif op==0x67 and f3==0:
        dest=(a+imm)&MASK & ~1
        if not target(dest): return trap('instruction-address-misaligned',dest)
        write(pc+4)
    elif op==0x63 and f3 in (0,1,4,5,6,7):
        offset=sign(((word>>31)&1)<<12 | ((word>>7)&1)<<11 | ((word>>25)&63)<<5 | ((word>>8)&15)<<1,13)
        take={0:a==b,1:a!=b,4:sign(a,32)<sign(b,32),5:sign(a,32)>=sign(b,32),6:a<b,7:a>=b}[f3]
        if take and not target(pc+offset): return trap('instruction-address-misaligned',(pc+offset)&MASK)
    elif op in (0x03,0x23):
        load=op==0x03
        allowed={0:1,1:2,2:4,4:1,5:2} if load else {0:1,1:2,2:4}
        if f3 not in allowed: return trap('illegal-instruction')
        size=allowed[f3]
        offset=imm if load else sign(((word>>25)<<5)|((word>>7)&31),12)
        address=(a+offset)&MASK
        prefix='load' if load else 'store'
        if address % size: return trap(prefix+'-address-misaligned',address)
        ram=0x10000000<=address and address+size-1<=0x1000ffff
        rom=address+size-1<=0xffff
        if ram or (load and rom):
            if load:
                v=sum(memory.get(address+i,0)<<(8*i) for i in range(size))
                value=sign(v,size*8) if f3 in (0,1) else v
                event['memory']={'operation':'read','address':address,'width':size,'value':v}
                write(value)
            else:
                event['memory']={'operation':'write','address':address,'width':size,'value':b&((1<<(8*size))-1)}
        elif 0x2000000c <= address and address+size-1 <= 0x2000000f:
            # Legal MMIO-1 register; this bounded step model does not simulate EVENTS.
            raise UnsupportedModelCase('MMIO-1 EVENTS is outside this model')
        elif address==0x20000008 and load and f3 in (0,4,2):
            # accepted OUTPUT transaction; full-buffer precondition is external
            event['mmio']={'operation':'output-read','address':address,'value':output}
            write(sign(output,8) if f3==0 else output)
        elif address==0x20000004 and not load and f3 in (0,2):
            event['mmio']={'operation':'input-write','address':address,'value':b&255}
        elif address==0x20000000 and load and f3==2:
            # externally specified full output buffer
            event['mmio']={'operation':'status-read','address':address,'value':2}
            write(2)
        else: return trap(prefix+'-access-fault',address)
    elif op==0x13:
        if f3==0: write(a+imm)
        elif f3==2: write(int(sign(a,32)<imm))
        elif f3==3: write(int(a<(imm&MASK)))
        elif f3==4: write(a^(imm&MASK))
        elif f3==6: write(a|(imm&MASK))
        elif f3==7: write(a&(imm&MASK))
        elif f3==1 and f7==0: write(a<<r2)
        elif f3==5 and f7==0: write(a>>r2)
        elif f3==5 and f7==0x20: write(sign(a,32)>>r2)
        else: return trap('illegal-instruction')
    elif op==0x33:
        sh=b&31
        if f3==0 and f7==0: write(a+b)
        elif f3==0 and f7==0x20: write(a-b)
        elif f3==1 and f7==0: write(a<<sh)
        elif f3==2 and f7==0: write(int(sign(a,32)<sign(b,32)))
        elif f3==3 and f7==0: write(int(a<b))
        elif f3==4 and f7==0: write(a^b)
        elif f3==5 and f7==0: write(a>>sh)
        elif f3==5 and f7==0x20: write(sign(a,32)>>sh)
        elif f3==6 and f7==0: write(a|b)
        elif f3==7 and f7==0: write(a&b)
        else: return trap('illegal-instruction')
    elif op==0x0f and f3==0:
        # Locally immediate completion; ordering requires separately specified observers.
        pass
    elif word==0x00000073: return trap('environment-call')
    elif word==0x00100073: return trap('breakpoint')
    else: return trap('illegal-instruction')
    return event
