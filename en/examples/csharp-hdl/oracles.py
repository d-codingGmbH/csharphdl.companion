"""Independently computed stimuli/expectations; no HDL parser or implementation import."""
from itertools import product

def bits(n,w=1): return format(n % (1<<w),f'0{w}b')
def combinational(inputs,expected):return {'inputs':inputs,'expect':expected}
def edge(inputs,initial,expected):return {'initial':initial,'inputs':{'Clock':'0',**inputs},'steps':[{'time':1,'set':{'Clock':'1'},'expect':expected}]}
def suite(ident):
 ident={'EX-029':'LP-01','EX-053':'LP-01','EX-054':'LP-01','EX-089':'LP-01','EX-023':'EX-081','EX-024':'EX-085'}.get(ident,ident)
 if ident=='EX-002' or ident=='EX-043':
  return [combinational(dict(zip(['Select','A','B'],map(str,(s,a,b)))),{'Y':str(b if s else a)}) for s,a,b in product(range(2),repeat=3)]
 if ident=='EX-004':
  return [combinational({'A':bits(a,4),'B':bits(b,4),'E':bits(29,8)}, {'Low':bits(13,4),'UnsignedLess':str(int(a<b)),'SignedLess':str(int((a if a<8 else a-16)<(b if b<8 else b-16))),'UnsignedA':bits(a,8),'SignedA':bits(a if a<8 else a-16,8),'Wrapped':bits(a+b,4),'ExtendedSum':bits(a+b,9)}) for a,b in product(range(16),repeat=2)]
 if ident=='EX-005':
  return [edge({'Reset':str(r),'Enable':str(e)},{'A':str(a),'B':str(b)}, {'A':str(0 if r else b if e else a),'B':str(0 if r else a if e else b)}) for a,b,r,e in product(range(2),repeat=4)]
 if ident=='EX-006':
  return [combinational({'Select':bits(s,2),'D0':'0001','D1':'0010','D2':'0100','D3':'1000','A':bits(a,4),'B':bits(b,4)}, {'Y':bits(1<<s,4),'OneHot':bits(1<<s,4),'Sum':bits(a+b,5)}) for s,a,b in product(range(4),range(16),range(16))]
 if ident=='EX-007':
  return [edge({'Reset':str(r),'Enable':str(e)},{'Count':bits(q,3)}, {'Count':bits(0 if r or q>=6 else (q+1)%6 if e else q,3)}) for q,r,e in product(range(8),range(2),range(2))]
 if ident in ('EX-008','EX-049','EX-052'):
  out=[];names=('Request','Finish','Ack') if ident=='EX-008' else ('Start','Done','Ready') if ident=='EX-049' else ('Start','Done','Ack')
  width=3 if ident=='EX-052' else 2;i,a,d=(1,2,4) if ident=='EX-052' else (0,1,2)
  for q,r,s,f,k in product(range(1<<width),range(2),range(2),range(2),range(2)):
   nxt=i if r else (a if s else i) if q==i else (d if f else a) if q==a else (i if k else d) if q==d else i
   expected={'State':bits(nxt,width),'Ready':str(int(nxt==i)),'Valid':str(int(nxt==d))}
   if ident=='EX-052':expected['Busy']=str(int(nxt==a))
   if ident=='EX-049':expected={'State':bits(nxt,width),'CanStart':str(int(nxt==i)),'Work':str(int(nxt==a)),'Valid':str(int(nxt==d)),'Accept':str(int(not r and nxt==i and s)),'Transfer':str(int(not r and nxt==d and k))}
   out.append(edge({'Reset':str(r),**dict(zip(names,map(str,(s,f,k))))},{'State':bits(q,width)},expected))
  if ident=='EX-052':
   from pathlib import Path
   source=(Path(__file__).resolve().parent.parent/'rtl-encodings/Hardware.cs').read_text()
   binary=source.replace('W3','W2').replace('Initial("001")','Initial("00")').replace('Hw.U<W2>(1)','Hw.U<W2>(IDLE)').replace('Hw.U<W2>(2)','Hw.U<W2>(1)').replace('Hw.U<W2>(4)','Hw.U<W2>(2)').replace('Hw.U<W2>(IDLE)','Hw.U<W2>(0)')
   for q,r,start,done,ack in product(range(4),range(2),range(2),range(2),range(2)):
    nxt=0 if r else (1 if start else 0) if q==0 else (2 if done else 1) if q==1 else (0 if ack else 2) if q==2 else 0
    case=edge({'Reset':str(r),'Start':str(start),'Done':str(done),'Ack':str(ack)},{'State':bits(q,2)}, {'State':bits(nxt,2),'Ready':str(int(nxt==0)),'Busy':str(int(nxt==1)),'Valid':str(int(nxt==2))})
    case['replace']={source:binary};out.append(case)
  return out
 if ident=='EX-034':
  return [combinational(dict(zip(['A','B','C'],map(str,(a,b,c)))),{'F':str(int(c or (a and b))),'G':str(int(not c or (not a and b)))}) for a,b,c in product(range(2),repeat=3)]
 if ident=='EX-032':
  out=[]
  for q,r,p,d in product(range(3),range(2),range(2),range(2)):
   nxt=0 if r else (q+1)%3 if p else q
   out.append(edge({'Reset':str(r),'Press':str(p),'Dark':str(d)},{'Mode':bits(q,2)},{'Mode':bits(nxt,2),'Light':str(d if nxt==0 else int(nxt==1))}))
  return out
 if ident=='EX-033':
  values=[0,1,2,63,127,128,129,254,255];out=[]
  for a,b in product(values,repeat=2):
   signed=lambda n:n if n<128 else n-256
   total=signed(a)+signed(b)
   out.append(combinational({'A':bits(a,8),'B':bits(b,8)},{'Result':bits(a+b,8),'Carry':str(int(a+b>=256)),'Overflow':str(int(not -128<=total<=127))}))
  return out
 if ident=='EX-042':
  return [edge({'Reset':str(r),'Load':str(l),'Enable':str(e),'X':bits(x,2),'Y':bits(y,2)},{'A':bits(a,2),'B':bits(b,2)}, {'A':bits(0 if r else x if l else b if e else a,2),'B':bits(0 if r else y if l else a if e else b,2)}) for a,b,r,l,e,x,y in product(range(4),range(4),range(2),range(2),range(2),range(4),range(4))]
 if ident=='LP-01':
  out=[]
  for pending,r,v,ready,data,value in product(range(2),range(2),range(2),range(2),[0,1,0x12,0xa5,255],[0,0x35,0xca,255]):
   take=v and (not pending or ready);pop=pending and ready
   nq=0 if r else 1 if take else 0 if pop else pending
   nd=data if r or not take else 255-value
   out.append(edge({'Reset':str(r),'InValid':str(v),'OutReady':str(ready),'InData':bits(value,8)}, {'Pending':str(pending),'Data':bits(data,8)}, {'Pending':str(nq),'Data':bits(nd,8),'OutValid':str(nq),'OutData':bits(nd,8),'InReady':str(int(not nq or ready))}))
  return out + buffer_traces()
 if ident=='EX-108':
  out=[]
  for q,y,vq,vy,r,v,x in product([0,5,15],[0,7,15],range(2),range(2),range(2),range(2),[0,1,13,15]):
   out.append(edge({'Reset':str(r),'InValid':str(v),'X':bits(x,4)}, {'Q':bits(q,4),'Y':bits(y,4),'Vq':str(vq),'Vy':str(vy)}, {'Q':bits(0 if r else (x+3)%16 if v else q,4),'Y':bits(0 if r else 15-q if vq else y,4),'Vq':str(0 if r else v),'Vy':str(0 if r else vq)}))
  return out
 if ident=='EX-047':
  out=[]
  # Chosen literal old-state combinations distinguish stall, reset and both pipeline stages.
  for v0,v1,r,v,ready in product(range(2),repeat=5):
   advance=not v1 or ready;p,add,res=600,9,777;a,b,c=255,17,31
   out.append(edge({'Reset':str(r),'InValid':str(v),'OutReady':str(ready),'A':bits(a,8),'B':bits(b,8),'C':bits(c,8)}, {'V0':str(v0),'V1':str(v1),'Product':bits(p,16),'Addend':bits(add,8),'Result':bits(res,17)}, {'V0':str(0 if r else v if advance else v0),'V1':str(0 if r else v0 if advance else v1),'Product':bits(a*b if not r and advance and v else p,16),'Addend':bits(c if not r and advance and v else add,8),'Result':bits(p+add if not r and advance and v0 else res,17)}))
  return out
 if ident in ('EX-081','EX-085'):
  return [edge({'Reset':str(r),'X':bits(x,8)},{'Q':bits(q,8),'Y':bits(y,8)},{'Q':bits(0 if r else 255-x,8),'Y':bits(0 if r else q,8),'Output':bits(0 if r else q,8)}) for r,x,q,y in product(range(2),[0,0x12,255],[0,0xa5,255],[0,0x35])]
 if ident=='EX-027':
  out=[]
  for a,b,v in product('01XZ',repeat=3):out.append(edge({'AsyncLevel':v},{'Stage1':a,'Stage2':b},{'Stage1':v,'Stage2':a}))
  return out
 if ident=='EX-080':
  return [edge({'Reset':str(r),'ScanEnable':str(e),'ScanIn':str(s),'D0':str(d0),'D1':str(d1)},{'Q0':str(q0),'Q1':str(q1)}, {'Q0':str(0 if r else s if e else d0),'Q1':str(0 if r else q0 if e else d1)}) for q0,q1,r,e,s,d0,d1 in product(range(2),repeat=7)]
 if ident=='EX-088':return [combinational({'V':v,'Convert':'0'},{'Y':str(int(v=='0')),'Binary':'0'}) for v in '01XZ']+[combinational({'V':v,'Convert':'1'},{'Y':str(int(v=='0')),'Binary':v}) for v in '01']
 return more(ident)


def more(ident):
 if ident=='EX-009':return [combinational({'X':bits(x,12)},{'Y':bits(4095-x,12)}) for x in range(4096)]
 if ident=='EX-036':
  return [edge({'Reset':str(r),'Enable':str(e)},{'Q':bits(q,3),'A':str(a),'B':str(b)}, {'Q':bits(0 if r else (q+1)%6 if e else q,3),'A':str(0 if r else b if e else a),'B':str(0 if r else a if e else b)}) for q,a,b,r,e in product(range(6),range(2),range(2),range(2),range(2))]
 if ident=='EX-010':return [edge({}, {'A':str(a),'B':str(b)}, {'A':'1','B':str(a),'Y':str(1^a)}) for a,b in product(range(2),repeat=2)]
 if ident=='EX-057':
  return [edge({'Reset':str(r),'Enable':str(e)},{'P':str(p),'Q':str(q)}, {'P':str(0 if r else 1 if e else p),'Q':str(0 if r else p if e else q),'Y':str(0 if r else (1^p) if e else p^q),'Z':str(1 if r else p if e else 1^(p^q))}) for p,q,r,e in product(range(2),repeat=4)]
 if ident=='EX-072':return [combinational({'A':str(a),'Enable':str(e)}, {'Original':str(1-a if e else 0),'Specialized':str(1-a)}) for a,e in product(range(2),repeat=2)]
 if ident=='EX-071':
  return [edge({'Reset':str(r),'Enable':str(e),'D':bits(d,2)},{'Q':bits(q,2),'H':str(h)}, {'Original':bits(0 if r else d if e else q,2),'Optimized':bits(0 if r else d if e else q,2)}) for q,h,r,e,d in product(range(4),range(2),range(2),range(2),range(4))]
 if ident=='EX-048':
  values=[0,1,2,63,127,128,129,254,255]
  return [combinational({'A':bits(a,8),'B':bits(b,8),'Threshold':bits(t,8)}, {'Y':bits(min(255,a+b),8),'Overflow':str(int(a+b>255)),'Alarm':str(int(a>t))}) for a,b,t in product(values,repeat=3)]
 if ident=='EX-084':return [combinational({'D':bits(d,8)}, {'Positional':bits(d,8),'WrongEqualIndex':bits(d,8)[::-1]}) for d in range(256)]
 if ident=='EX-087':
  return [combinational({'B':bits(b,8)},{'SignExtended':bits(b if b<128 else b-256,16),'ZeroExtended':bits(b,16),'ExtendAfterAdd':bits((b+1)%256,16),'AddAfterExtend':bits(b+1,16),'SignedLessThanOne':str(int(b==0 or b>=128)),'UnsignedLessThanOne':str(int(b==0))}) for b in range(256)]
 if ident=='EX-127':
  out=[]
  for sticky,armed,r,tr,v,w,l,b,event,err,unsup in product(range(2),repeat=11):
   accept=not r and tr and armed and v;fail=err or unsup;clear=accept and not fail and w and l and b
   ns=0 if r else int(event or (sticky and not clear));na=0 if r or accept else 1 if not v else armed
   ready=int(not r and tr and na);accepted=ready and v;failed=accepted and fail
   out.append(edge(dict(zip(['Reset','TargetReady','Valid','Write','Lane0','WriteBit','Event','ResponseError','Unsupported'],map(str,(r,tr,v,w,l,b,event,err,unsup)))), {'Sticky':str(sticky),'Armed':str(armed)}, {'Sticky':str(ns),'Armed':str(na),'Ready':str(ready),'Accepted':str(int(accepted)),'Failed':str(int(failed)),'ReadBit':str(int(ns and accepted and not failed and not w and l))}))
  return out
 if ident in ('EX-101','EX-031'):
  # An independent transaction queue, exercising long reset/stall/replacement sequences.
  import random
  rng=random.Random(101);out=[]
  for run in range(8):
   queue=[];first=second=0;steps=[]
   for cycle in range(160):
    r=int(cycle==0 or rng.randrange(37)==0);v=rng.randrange(2);ready=rng.randrange(2);data=rng.randrange(256)
    inputs={'Reset':str(r),'InValid':str(v),'OutReady':str(ready),'InData':bits(data,8)}
    steps.append({'time':2*cycle+1,'set':{'Clock':'0',**inputs}})
    pop=bool(queue) and ready;take=v and (len(queue)<2 or ready);old=list(queue)
    if r:queue=[]
    else:
     if pop:queue.pop(0)
     if take:queue.append(255-data)
     if pop:
      if len(old)==2:first=second
      elif take:first=255-data
     elif take and not old:first=255-data
     if take and ((not pop and len(old)==1) or (pop and len(old)==2)):second=255-data
    assert queue==([first,second][:len(queue)] if len(queue)==2 else [first] if queue else [])
    steps.append({'time':2*cycle+2,'set':{'Clock':'1'},'expect':{'Count':bits(len(queue),2),'OutValid':str(int(bool(queue))),'InReady':str(int(len(queue)<2 or ready)),'OutData':bits(first,8)}})
   out.append({'inputs':{'Clock':'0','Reset':'0','InValid':'0','OutReady':'0','InData':'00000000'},'steps':steps})
  return out
 if ident=='EX-003':return [combinational({'Enable':str(e),'D':bits(d,12)},{'Q':bits(d if e else 0,12)}) for e,d in product(range(2),[0,1,0x2f1,0x842,0xfff])]
 if ident in ('EX-109','EX-112'):
  out=[]
  for count,invert in product(range(5) if ident=='EX-109' else [0,2,4],range(2)):
   steps=[];state=[0]*4
   for cycle in range(24):
    r=int(cycle in (0,13));en=[(cycle>>i)&1 for i in range(4)];data=[(17*cycle+i*31)%256 for i in range(4)]
    steps.append({'time':cycle*2+1,'set':{'Clock':'0','Reset':str(r),'Enable':bits(sum(en[i]<<i for i in range(4)),4),'Data':bits(sum(data[i]<<(i*8) for i in range(4)),32)}})
    state=[0 if r or i>=count else (255-data[i] if invert else data[i]) if en[i] else state[i] for i in range(4)]
    steps.append({'time':cycle*2+2,'set':{'Clock':'1'},'expect':{'Output':bits(sum(state[i]<<(i*8) for i in range(4)),32)}})
   replacements={('const int Count = 3' if ident=='EX-109' else 'const int Groups = 2'):(f'const int Count = {count}' if ident=='EX-109' else f'const int Groups = {count//2}'),
    'Hw.Read(D) ^ Hw.U<W8>(255)':'Hw.Read(D) ^ Hw.U<W8>(255)' if invert else 'Hw.Read(D)'}
   if ident=='EX-109' and count!=3:
    replacements[published_wiring('generate-channel-bank')]=wire_body(8,32,count,4)
   elif ident=='EX-112' and count!=4:
    replacements[published_wiring('generate-multichannel-reference')]=wire_body(16,32,count//2,4,True)
   out.append({'replace':replacements,'inputs':{'Clock':'0','Reset':'0','Enable':'0000','Data':'0'*32},'steps':steps})
  return out
 if ident=='EX-041':
  vals='01XZ';resolution=['0XX0','X1X1','XXXX','01XZ'];androws=['0000','01XX','0XXX','0XXX']
  cases=[combinational({'A':a,'B':b},{'Result':resolution[i][j],'And':androws[i][j]}) for i,a in enumerate(vals) for j,b in enumerate(vals)]
  return cases + resolution_cardinality('EX-041')
 if ident=='EX-110':
  from pathlib import Path
  rows=[line.split() for line in (Path(__file__).resolve().parent.parent/'nine-state-resolution/expected-values.txt').read_text().splitlines() if line.strip() and not line.lstrip().startswith('#')]
  vals='UX01ZWLH-';out=[]
  for i,a in enumerate(vals):
   for j,b in enumerate(vals):
    norm=lambda x:'0' if x in '0L' else '1' if x in '1H' else x
    x,y=norm(a),norm(b);both='0' if '0' in (x,y) else 'U' if 'U' in (x,y) else '1' if x==y=='1' else 'X'
    out.append(combinational({'A':a,'B':b},{'Result':rows[i][j+1],'And':both}))
  return out + resolution_cardinality('EX-110')
 if ident=='EX-113':return multidriver_cases()
 return extra(ident)


def extra(ident):
 if ident=='EX-045':
  return [combinational({'Enable':str(e),'Address':bits(a,3),'Request':bits(r,4)}, {'Select':bits(1<<a if e and a<5 else 0,5),'Invalid':str(int(e and a>=5)),'Grant':bits(1<<(r.bit_length()-1) if r else 0,4),'Index':bits(max(0,r.bit_length()-1),2),'Valid':str(int(r!=0))}) for e,a,r in product(range(2),range(8),range(16))]
 if ident=='EX-046':
  out=[]
  for n in range(1,17):
   w=max(1,(n-1).bit_length())
   for q,r,e in product(range(1<<w),range(2),range(2)):
    case=edge({'Reset':str(r),'Enable':str(e)},{'Q':bits(q,w)},{'Q':bits(0 if r or q>=n else (q+1)%n if e else q,w)})
    case['replace']={'const int Modulus = 6':f'const int Modulus = {n}','W3':f'W{w}'};out.append(case)
  return out
 if ident=='EX-051':
  out=[]
  for n in range(1,10):
   w=max(1,(n-1).bit_length())
   for e,a in product(range(2),range(1<<w)):
    case=combinational({'Enable':str(e),'Index':bits(a,w),**{f'Data[{i}]':bits(17*i+3,8) for i in range(n)}},{'Valid':str(int(e and a<n)),'Selected':bits(17*a+3 if e and a<n else 0,8),'Mask':bits(1<<a if e and a<n else 0,n)})
    # Separate placeholders avoid replacing the width of the output mask accidentally.
    case['replace']={'const int Count = 5':f'const int Count = {n}','Bits<W3>':'Bits<INDEX>','Hw.U<W3>':'Hw.U<INDEX>','W5':f'W{n}','INDEX':f'W{w}'};out.append(case)
  return out
 if ident in ('EX-094','EX-050'):
  import random
  out=[];rng=random.Random(5096);depth=4 if ident=='EX-094' else 3
  for mode in range(3 if depth==4 else 2):
   mem=[0]*depth;q=0;steps=[]
   for cycle in range(240):
    r=int(cycle==0 or rng.randrange(31)==0);re=rng.randrange(2);we=rng.randrange(2);ra=rng.randrange(4);wa=ra if cycle%3==0 else rng.randrange(4);d=rng.randrange(256);mask=rng.randrange(4)
    x={'Reset':str(r),'ReadEnable':str(re),'WriteEnable':str(we),'ReadAddress':bits(ra,2),'WriteAddress':bits(wa,2),'WriteData':bits(d,8)}
    if depth==4:x['Mask']=bits(mask,2)
    steps.append({'time':2*cycle+1,'set':{'Clock':'0',**x},'expect':{'ReadQ':bits(q,8)}})
    rok=re and ra<depth;wok=we and wa<depth and (mask!=0 if depth==4 else True);new=d
    if wok and depth==4:
     new=(d&15 if mask&1 else mem[wa]&15)|(d&240 if mask&2 else mem[wa]&240)
    if r:
     if depth==4:q=0
     valid=0
    else:
     valid=int(rok)
     if rok:
      collision=wok and ra==wa
      q=new if collision and mode==1 else q if collision and mode==2 else mem[ra]
     if wok:mem[wa]=new
    expected={'ReadQ':bits(q,8),**{f'Words[{i}]':bits(m,8) for i,m in enumerate(mem)}}
    if depth==3:expected['OutValid']=str(valid)
    steps.append({'time':2*cycle+2,'set':{'Clock':'1'},'expect':expected})
   sourceconf={'const int Collision = 0':f'const int Collision = {mode}'} if depth==4 else {'const bool WriteFirst = false':f'const bool WriteFirst = {str(bool(mode)).lower()}'}
   x={'Clock':'0','Reset':'0','ReadEnable':'0','WriteEnable':'0','ReadAddress':'00','WriteAddress':'00','WriteData':'00000000'}
   if depth==4:x['Mask']='00'
   out.append({'replace':sourceconf,'inputs':x,'steps':steps})
  return out
 if ident=='EX-119':
  import random
  rng=random.Random(119);words=[0,0xffffffff]+[1<<i for i in range(32)]+[rng.getrandbits(32) for i in range(256)]
  sign=lambda n,w:n if n<(1<<(w-1)) else n-(1<<w)
  return [combinational({'Instruction':bits(x,32)},{'I':bits(sign(x>>20,12),32),'S':bits(sign(((x>>25)<<5)|((x>>7)&31),12),32),'B':bits(sign(((x>>31)<<12)|(((x>>7)&1)<<11)|(((x>>25)&63)<<5)|(((x>>8)&15)<<1),13),32),'J':bits(sign(((x>>31)<<20)|(((x>>12)&255)<<12)|(((x>>20)&1)<<11)|(((x>>21)&1023)<<1),21),32),'U':bits(x&0xfffff000,32)}) for x in words]
 if ident=='EX-117':
  import random
  rng=random.Random(117);mem=[0]*32;steps=[]
  for cycle in range(512):
   r=int(cycle in (0,257));we=rng.randrange(2);wa=cycle%32;ra=wa if cycle%3 else rng.randrange(32);rb=rng.randrange(32);d=rng.getrandbits(32)
   x={'Reset':str(r),'WriteEnable':str(we),'WriteAddress':bits(wa,5),'ReadAddress1':bits(ra,5),'ReadAddress2':bits(rb,5),'WriteData':bits(d,32)}
   steps.append({'time':2*cycle+1,'set':{'Clock':'0',**x},'expect':{'ReadData1':bits(mem[ra],32),'ReadData2':bits(mem[rb],32)}})
   if r:mem=[0]*32
   elif we and wa:mem[wa]=d
   steps.append({'time':2*cycle+2,'set':{'Clock':'1'},'expect':{'ReadData1':bits(mem[ra],32),'ReadData2':bits(mem[rb],32)}})
  return [{'inputs':{'Clock':'0','Reset':'0','WriteEnable':'0','WriteAddress':'00000','ReadAddress1':'00000','ReadAddress2':'00000','WriteData':'0'*32},'steps':steps}]
 if ident=='EX-116':
  values=[0,1,31,32,33,64,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];out=[];sg=lambda x:x if x<0x80000000 else x-0x100000000
  for a,b in product(values,repeat=2):
   expected=[a+b,a-b,a&b,a|b,a^b,int(sg(a)<sg(b)),int(a<b),a<<(b&31),a>>(b&31),sg(a)>>(b&31)]
   for op,y in enumerate(expected):out.append(combinational({'Operation':bits(op,4),'A':bits(a,32),'B':bits(b,32)},{'Result':bits(y,32)}))
  return out
 return structures(ident)


def structures(ident):
 if ident=='EX-028':
  out=[]
  for mode in range(3):
   mem=[0x12,0x34,0x56,0x78];rom=[0xc3,0x5a,0,0xff];q=rq="XXXXXXXX";steps=[]
   for cycle,(re,we,ra,wa) in enumerate(product(range(2),range(2),range(4),range(4))):
    d=(cycle*17)%256
    x={'Clock':'0','ReadEnable':str(re),'WriteEnable':str(we),'ReadAddress':bits(ra,2),'WriteAddress':bits(wa,2),'WriteData':bits(d,8)}
    steps.append({'time':2*cycle+1,'set':x})
    if re:
     rq=rom[ra];q=d if we and ra==wa and mode==1 else q if we and ra==wa and mode==2 else mem[ra]
    if we:mem[wa]=d
    steps.append({'time':2*cycle+2,'set':{'Clock':'1'},'expect':{'ReadQ':q if isinstance(q,str) else bits(q,8),'RomQ':rq if isinstance(rq,str) else bits(rq,8)}})
   out.append({'replace':{'MemoryCollisionMode.ReadFirst':['MemoryCollisionMode.ReadFirst','MemoryCollisionMode.WriteFirst','MemoryCollisionMode.NoChange'][mode]},'inputs':{'Clock':'0','ReadEnable':'0','WriteEnable':'0','ReadAddress':'00','WriteAddress':'00','WriteData':'00000000'},'steps':steps})
  return out
 if ident=='EX-104':
  import random
  rng=random.Random(104);queue=[];p=[0,0];d=[0,0];steps=[]
  for cycle in range(256):
   r=int(cycle in (0,73,191));v=rng.randrange(2);ready=rng.randrange(2);data=rng.randrange(256)
   steps.append({'time':2*cycle+1,'set':{'Clock':'0','Reset':str(r),'InValid':str(v),'OutReady':str(ready),'InData':bits(data,8)}})
   rb=not p[1] or ready;ra=not p[0] or rb;take=v and ra;pop=p[1] and ready
   if r:queue=[];p=[0,0]
   else:
    if pop:assert queue.pop(0)==d[1]
    if take:queue.append(data)
    if rb:
     if p[0]:d[1]=255-d[0]
     p[1]=p[0]
    if ra:
     if v:d[0]=255-data
     p[0]=v
   expected={'InReady':str(int(not p[0] or (not p[1] or ready))),'OutValid':str(p[1]),'OutData':bits(d[1],8)}
   steps.append({'time':2*cycle+2,'set':{'Clock':'1'},'expect':expected})
  return [{'inputs':{'Clock':'0','Reset':'0','InValid':'0','OutReady':'0','InData':'00000000'},'steps':steps}]
 if ident=='EX-066':return [edge({'U':str(u)},{'X':str(x),'Y':str(y),'Z':str(z)},{'X':str(u if x==y else 1),'Y':str(u if x==y else 0),'Z':'0'}) for x,y,z,u in product(range(2),repeat=4)]
 return final_models(ident)

def hardware_source(folder):
 from pathlib import Path
 return (Path(__file__).resolve().parent.parent/folder/'Hardware.cs').read_text()

def published_wiring(folder):
 # The last marked block connects the top-level lanes or groups.
 source=hardware_source(folder)
 start=source.rindex('        // BEGIN FIXED WIRING')
 end='        // END FIXED WIRING'
 return source[start:source.index(end,start)+len(end)]

def wire_body(word,packed,n,en=0,top=False):
 lines=['        // BEGIN FIXED WIRING',f'        var result = Hw.U<W{packed}>(0);']
 for i in range(n):
  lines +=[f'        Hw.Drive(Outputs[{i}], Hw.To<W{word}>.Slice(Hw.Read(Data), {i*word+word-1}, {i*word}));',f'        result = result | Hw.ShiftLeft(Hw.To<W{packed}>.ZeroExtend(Hw.Read(Inputs[{i}])), {i*word});']
  if top:lines+=[f'        Hw.Drive(Enables[{i}], Hw.To<W2>.Slice(Hw.Read(Enable), {i*2+1}, {i*2}));']
  elif en:lines+=[f'        Hw.Drive(Enables[{i}], ~Hw.Equal(Hw.Read(Enable) & Hw.U<W{en}>({1<<i}), Hw.U<W{en}>(0)));']
 return '\n'.join(lines+['        Hw.Drive(Output, result);','        // END FIXED WIRING'])


def final_models(ident):
 if ident=='EX-040':
  out=suite('EX-004')
  for case in out:
   a, b = (int(case['inputs'][port], 2) for port in ('A', 'B'))
   case['expect']['Difference'] = bits(a-b, 4)
   case['expect']['WideDifference'] = bits((a if a<8 else a-16) - (b if b<8 else b-16), 5)
  for unknown in ('1X00', '1Z00', '0X00', '0Z00'):
   for a, b in ((unknown, '0001'), ('0001', unknown)):
    out.append(combinational({'A':a, 'B':b, 'E':'00000000'},
                             {'Difference':'XXXX', 'WideDifference':'XXXXX',
                              'SignedLess':'X', 'UnsignedLess':'X'}))
  return out
 if ident=='EX-037':
  out=[]
  for q,p,r,e,v,ready in product(range(6),range(2),range(2),range(2),range(2),range(2)):
   take=(not p or ready) and v;np=v if not p or ready else p;nd=0x35 if take else 0xa5
   out.append(edge({'Reset':str(r),'Enable':str(e),'InValid':str(v),'OutReady':str(ready),'InData':bits(0x35,8)},{'Count':bits(q,3),'Pending':str(p),'Data':bits(0xa5,8)}, {'Count':bits(0 if r else (q+1)%6 if e else q,3),'Pending':str(np),'Data':bits(nd,8),'OutValid':str(np),'InReady':str(int(not np or ready))}))
  return out
 if ident=='EX-065':
  return [edge({'Reset':str(r),'Valid':str(v),'X':str(x),'Ready':str(ready)},{'P':str(p),'B':str(b)},{'P':str(0 if r else p if p and not ready else v),'B':str(0 if r else b if p and not ready else 1-x if v else 0)}) for p,b,r,v,x,ready in product(range(2),repeat=6)]
 if ident=='EX-106':return [combinational({'Packed':bits(x,12)},{'Channel0':bits(x&15,4),'Channel1':bits((x>>4)&15,4),'Channel2':bits(x>>8,4),'Repacked':bits(x,12)}) for x in range(4096)]
 if ident=='EX-070':
  cases=extra('EX-094')[:1]
  for c in cases:
   del c['replace'];c['inputs'].pop('Mask')
   mem=[0]*4;q=0
   for i in range(0,len(c['steps']),2):
    before,after=c['steps'][i:i+2];x=before['set'];x.pop('Mask');r=int(x['Reset']);re=int(x['ReadEnable']);we=int(x['WriteEnable']);ra=int(x['ReadAddress'],2);wa=int(x['WriteAddress'],2);d=int(x['WriteData'],2)
    before['expect']={'Q':bits(q,8)}
    if r:q=0
    else:
     if re:q=mem[ra]
     if we:mem[wa]=d
    after['expect']={'Q':bits(q,8),**{f'Words[{j}]':bits(m,8) for j,m in enumerate(mem)}}
  return cases
 if ident=='EX-017':return suite('LP-01')
 if ident=='EX-118':
  import json
  from pathlib import Path
  base=Path(__file__).resolve().parent;codes=json.loads((base/'decoder-operations.json').read_text());data=json.loads((base.parent/'rv32i-decoder/expected-values.json').read_text())
  out=[]
  for case in data['cases']:
   word=case['word'];e=case['expected'];name=e.get('mnemonic');legal=int(e['status']=='modeled');classification=e.get('classification')
   out.append(combinational({'Instruction':bits(word,32)},{'Operation':bits(codes[name] if legal else 0,6),'Legal':str(legal),'Destination':bits((word>>7)&31,5),'Source1':bits((word>>15)&31,5),'Source2':bits((word>>20)&31,5),'Nop':str(int(classification=='NOP')),'Hint':str(int(classification=='HINT'))}))
  return out
 if ident=='EX-125':return [combinational({'Predecessors':bits(p,4),'Successors':bits(s,4),'Pending':bits(a,4)},{'Complete':str(int(s==0 or p&a==0))}) for p,s,a in product(range(16),repeat=3)]
 return hierarchy_cases(ident)


def buffer_traces():
 import random
 rng=random.Random(1);pending=0;data=0;queue=[];steps=[]
 for cycle in range(512):
  r=int(cycle in (0,97,201,397));v=rng.randrange(2);ready=rng.randrange(2);value=rng.randrange(256);ir=int(not pending or ready)
  inputs={'Reset':str(r),'InValid':str(v),'OutReady':str(ready),'InData':bits(value,8)}
  steps.append({'time':2*cycle+1,'set':{'Clock':'0',**inputs}})
  before={'OutValid':str(pending),'InReady':str(ir),'OutData':bits(data,8)}
  if r:queue=[];pending=0
  else:
   if pending and ready:assert queue.pop(0)==data;pending=0
   if v and ir:queue.append(255-value);data=255-value;pending=1
  assert len(queue)==pending and (not queue or queue[0]==data)
  steps.append({'time':2*cycle+2,'set':{'Clock':'1'},'before':before,'expect':{'OutValid':str(pending),'OutData':bits(data,8),'InReady':str(int(not pending or ready))}})
 return [{'inputs':{'Clock':'0','Reset':'0','InValid':'0','OutReady':'0','InData':'00000000'},'steps':steps}]

def hierarchy(n,k,w):
 def wire(name,count,width,total):
  lines=[f'[Module]\npublic class {name}\n{{',f'    public Input<Bits<W{total}>> D;',f'    public Output<Bits<W{total}>> Q;',f'    [HardwareArray({count})] public Input<Bits<W{width}>>[] Inputs;',f'    [HardwareArray({count})] public Output<Bits<W{width}>>[] Outputs;','','    [Combinational]','    public void Evaluate()','    {',f'        var result = Hw.U<W{total}>(0);']
  for i in range(count):lines +=[f'        Hw.Drive(Outputs[{i}], Hw.To<W{width}>.Slice(Hw.Read(D), {i*width+width-1}, {i*width}));',f'        result = result | Hw.ShiftLeft(Hw.To<W{total}>.ZeroExtend(Hw.Read(Inputs[{i}])), {i*width});']
  return '\n'.join(lines+['        Hw.Drive(Q, result);','    }','}'])+'\n'
 def bank(name,child,count,width,total,wireclass):
  return f'''[Module]
public class {name}
{{
    public Input<Logic4> Enable;
    public Input<Bits<W{total}>> D;
    public Output<Bits<W{total}>> Q;
    [Instance]
    [Connect("D", nameof(D))]
    [Connect("Q", nameof(Q))]
    public {wireclass} Wire;
    [Instance]
    [Repeat(0, {count}, 1, "units")]
    [Connect("Enable", nameof(Enable))]
    [Connect("D", "Wire.Outputs[$index]")]
    [Connect("Q", "Wire.Inputs[$index]")]
    public {child}[] Units;
}}
'''
 source = f'''using CSharpHDL;
using BookWidths;

namespace Book.EX039;

[Module]
public class Lane
{{
    public Input<Logic4> Enable;
    public Input<Bits<W{w}>> D;
    public Output<Bits<W{w}>> Q;

    [Combinational]
    public void Evaluate() => Hw.Drive(Q, Hw.Mux(Hw.Read(Enable), Hw.Read(D), Hw.U<W{w}>(0)));
}}
'''+wire('BankWire',k,w,k*w)+bank('Bank','Lane',k,w,k*w,'BankWire')+wire('TopWire',n,k*w,n*k*w)+bank('Hardware','Bank',n,k*w,n*k*w,'TopWire')
 import re
 source=re.sub(r'(?<=\S)\n[ \t]*\{', ' {',source)
 return source.replace('}\n[Module]', '}\n\n[Module]')


def hierarchy_cases(ident):
 if ident=='EX-039':
  out=[]
  for n,k,w in [(2,3,4),(3,2,8)]:
   size=n*k*w;values=[0,(1<<size)-1]+[1<<i for i in range(size)]+[sum((i+1)<<(i*w) for i in range(n*k))]
   for enable,x in product(range(2),values):
    case=combinational({'Enable':str(enable),'D':bits(x,size)},{'Q':bits(x if enable else 0,size)})
    if (n,k,w)!=(2,3,4):case['replace']={hardware_source('hierarchy'):hierarchy(n,k,w)}
    out.append(case)
  return out
 return multiclock_cases(ident)


def resolution_cardinality(ident):
 # Actual native variants with no driver and with one driver, including singleton '-'.
 from pathlib import Path
 folder='four-state-resolution' if ident=='EX-041' else 'nine-state-resolution'
 domain='Logic4' if ident=='EX-041' else 'StdLogic9'
 source=(Path(__file__).resolve().parent.parent/folder/'Hardware.cs').read_text()
 single=source.replace(f'public Driver<{domain}> First, Second;',f'public Driver<{domain}> First;').replace('    [Combinational] public void DriveSecond() => Hw.Drive(Second, Hw.Read(B));\n','')
 empty=single.replace(f'    [DriverFor(nameof(Net))]\n    [Initial("Z")]\n    public Driver<{domain}> First;\n','').replace('    [Combinational] public void DriveFirst() => Hw.Drive(First, Hw.Read(A));\n','')
 cases=[]
 for a in ('01XZ' if ident=='EX-041' else 'UX01ZWLH-'):
  for count,variant in [(0,empty),(1,single)]:
   cases.append({'replace':{source:variant},'inputs':{'A':a,'B':'0'},'expect':{'Result':'Z' if count==0 else a}})
 return cases


def multiclock_cases(ident):
 import importlib.util
 from pathlib import Path
 folder='cdc-handshake' if ident=='EX-093' else 'asynchronous-fifo'
 path=Path(__file__).resolve().parent.parent/folder/'check.py'
 spec=importlib.util.spec_from_file_location('book_'+ident.replace('-',''),path)
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 steps=[]
 if ident=='EX-093':
  for row in module.EXPECTED:
   t,domain,req,data,r1,r2,ack,a1,a2,captured=row
   steps.append({'time':2*t-1,'set':{'SourceClock':'0','DestinationClock':'0','Offer':str(int(t==1)),'OfferedWord':'10100101'}})
   expected=dict(zip(['Request','Data','R1','R2','Ack','A1','A2'],[str(req),bits(data,8),str(r1),str(r2),str(ack),str(a1),str(a2)]))
   expected['Ready']=str(int(t==41))
   if captured is not None:expected['Captured']=bits(captured,8)
   steps.append({'time':2*t,'set':{('SourceClock' if domain=='S' else 'DestinationClock'):'1'},'expect':expected})
  return [{'inputs':{'SourceClock':'0','DestinationClock':'0','ResetRequest':'0','Offer':'0','OfferedWord':'00000000'},'steps':steps}]
 if ident=='EX-095':
  # Independent integer occupancy/queue and literal Gray decode table.
  decode=[0,1,3,2,7,6,4,5];encode=[0,1,3,2,6,7,5,4]
  w=r=rs1=rs2=ws1=ws2=0;words=[0]*4;out=0;queue=[];wa=ra=0
  for t,domain,value in module.EVENTS:
   write=domain=='W';offer=write and value is not None;want=not write and value
   x={'SourceClock':'0','DestinationClock':'0','Offer':str(int(bool(offer))),'Want':str(int(bool(want))),'OfferedWord':bits(ord(value) if offer else 0,8)}
   steps.append({'time':2*t-1,'set':x})
   full=(w-decode[rs2])%8==4;empty=r==decode[ws2]
   if write:
    wa=int(offer and not full)
    if wa:
     word=ord(value);words[w%4]=word;queue.append(word);w=(w+1)%8
    rs2,rs1=rs1,encode[r]
   else:
    ra=int(want and not empty)
    if ra:
     out=words[r%4];assert out==queue.pop(0);r=(r+1)%8
    ws2,ws1=ws1,encode[w]
   expected={'W':bits(w,3),'R':bits(r,3),'ReadSync1':bits(rs1,3),'ReadSync2':bits(rs2,3),'WriteSync1':bits(ws1,3),'WriteSync2':bits(ws2,3),'Full':str(int((w-decode[rs2])%8==4)),'Empty':str(int(r==decode[ws2])),'WriteAccepted':str(wa),'ReadAccepted':str(ra),'ReadData':bits(out,8)}
   steps.append({'time':2*t,'set':{('SourceClock' if write else 'DestinationClock'):'1'},'expect':expected})
  assert not queue
  return [{'inputs':{'SourceClock':'0','DestinationClock':'0','ResetRequest':'0','Offer':'0','Want':'0','OfferedWord':'00000000'},'steps':steps}]
 return rv_components(ident)


def multidriver_cases():
 import json
 from pathlib import Path
 folder=Path(__file__).resolve().parent.parent/'multiple-driver-reference'
 data=json.loads((folder/'expected-values.json').read_text());vals=data['symbols'];rows=data['pair_rows'];out=[]
 source=(folder/'Hardware.cs').read_text()
 single=source.replace('First, Second, Third;','First;').replace('    [Combinational] public void ContributeSecond() => Hw.Drive(Second, Hw.Read(B));\n','').replace('    [Combinational] public void ContributeThird() => Hw.Drive(Third, Hw.Read(C));\n','')
 four=lambda a:'0' if a in '0L' else '1' if a in '1H' else 'Z' if a=='Z' else 'X'
 for a in vals:
  out.append({'replace':{source:single},'inputs':{'A':a,'B':'Z','C':'Z'},'expect':{'Raw':a,'Four':four(a)}})
 for a,b,c in product(vals,repeat=3):
  raw='Z'
  for d in (a,b,c):raw=rows[vals.index(raw)][vals.index(d)]
  out.append(combinational({'A':a,'B':b,'C':c},{'Raw':raw,'Four':four(raw)}))
 return out


def rv_components(ident):
 if ident=='EX-121':
  from pathlib import Path
  import json
  data=json.loads((Path(__file__).resolve().parent.parent/'rv32i-control-flow-reference/expected-values.json').read_text());codes=['BEQ','BNE','BLT','BGE','BLTU','BGEU','JAL','JALR'];out=[]
  for c in data['cases']:
   x,e=c['input'],c['expected'];op=x['op'];trap=e['trap'] is not None and e['trap']['cause']=='instruction-address-misaligned'
   # Later fetch faults are external to this combinational PC transition.
   expected={'NextPC':bits(int(e['pc'],16),32),'Misaligned':str(int(trap)),'Link':bits(x['pc']+4,32),'WriteLink':str(int(not trap and op in ('JAL','JALR') and x['rd']!=0)) if op in ('JAL','JALR') else '0'}
   if e['taken'] is not None:expected['Taken']=str(int(e['taken']))
   out.append(combinational({'PC':bits(x['pc'],32),'A':bits(x.get('a',0),32),'B':bits(x.get('b',0),32),'Immediate':bits(x['imm'],32),'Destination':bits(x.get('rd',0),5),'Operation':bits(codes.index(op),3)},expected))
  return out
 if ident=='EX-122':
  out=[];sg=lambda x,w:x if x<(1<<(w-1)) else x-(1<<w)
  for size,store,signed,base,imm in product(range(3),range(2),range(2),[0,1,2,3,0xfffc,0xfffd,0xffff,0x10000,0x0fffffff,0x10000000,0x1000fffc,0x1000ffff,0x10010000,0xffffffff],[0,1,0xfff,0x800]):
   length=1<<size;address=(base+sg(imm,12))%(1<<32);end=address+length-1;mis=address%length!=0;allowed=(not store and end<=0xffff) or (0x10000000<=address<=end<=0x1000ffff);request=not mis and allowed;lane=address%4;data=0xa5c37e91;read=0x807f01ff
   expected={'Address':bits(address,32),'Aligned':bits(address&0xfffffffc,32),'Misaligned':str(int(mis)),'AccessFault':str(int(not mis and not allowed)),'Request':str(int(request))}
   if request:
    expected['Mask']=bits(((1<<length)-1)<<lane,4);expected['Positioned']=bits((data% (1<<(8*length)))<<(8*lane),32)
    value=(read>>(8*lane))% (1<<(8*length));expected['Loaded']=bits(sg(value,8*length) if signed else value,32)
   out.append(combinational({'Size':bits(size,2),'Store':str(store),'Signed':str(signed),'Base':bits(base,32),'Offset':bits(imm,12),'WriteData':bits(data,32),'ReadWord':bits(read,32)},expected))
  return out
 raise ValueError('Missing independent oracle: '+ident)
