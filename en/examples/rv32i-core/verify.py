"""Cycle-aware comparison of the native complete core to an independent ISA model."""
import hashlib
import json
from pathlib import Path
from reference import Reference,TRAP_CODES
from transport import values,registers

HERE=Path(__file__).resolve().parent


class Mismatch(AssertionError):pass


def require(condition,detail):
    if not condition:raise Mismatch('RV32_NATIVE_MISMATCH '+detail)


class Run:
    def __init__(self,native,case):
        self.native=native;self.case=case;self.reference=Reference(case);self.host_memory=dict(self.reference.memory)
        self.plan=self.reference.plan();self.checks=0;self.cycles=0;self.bus_trace=[];self.accepts=[];self.trap=None
        self.writes=0;self.reads=0;self.fetch_age=0;self.data_age=0;self.fetch_key=None;self.data_key=None;self.stalled=None
        self.reset_done=False;self.reset_count=0;self.waits=0
    def equal(self,actual,expected,field):
        self.checks+=1;require(actual==expected,f"{self.case['name']} cycle={self.cycles} {field}: {actual!r} expected {expected!r}")
    def word(self,address):return sum(self.host_memory.get(address+i,0)<<(8*i) for i in range(4))
    def initial(self):
        types=json.loads((HERE/'ports.json').read_text())['systemInputs']
        inputs={k:(0,1 if t=='Logic4' else int(t.split('W')[1].split('>')[0])) for k,t in types.items()}
        inputs['Reset']=(1,1);inputs['DeviceReady']=(1,1)
        return self.native.start(inputs)
    def stimuli(self,state):
        fkey=state['FetchAddress'] if state['FetchValid'] else None
        self.fetch_age=self.fetch_age+1 if fkey is not None and fkey==self.fetch_key else 0;self.fetch_key=fkey
        dkey=(state['BusAddress'],state['BusWrite'],state['BusMask'],state['BusWriteData'] if state['BusWrite'] else 0) if state['BusValid'] else None
        self.data_age=self.data_age+1 if dkey is not None and dkey==self.data_key else 0;self.data_key=dkey
        fetch_ready=int(self.fetch_age>=self.case.get('fetch_wait',0))
        delay=self.case.get('delay_pc',{}).get(self.reference.pc,self.case.get('data_wait',0))
        ready=int(self.data_age>=delay)
        fault=int(self.reference.pc in self.case.get('data_faults',[]))
        if self.case.get('error_while_waiting') and not ready:fault=1
        event=int(self.cycles in self.case.get('events',[]))
        if self.case.get('event_on_clear') and state['BusValid'] and state['BusAddress']==0x2000000c and state['BusWrite']:event=1
        reset=int(self.cycles<2)
        if not reset and not self.reset_done and 'reset_phase' in self.case and state['Phase']==self.case['reset_phase'] and len(self.reference.commits)>=self.case.get('reset_after',1):
            reset=1;self.reset_done=True;self.reset_count+=1
        return {'Clock':(0,1),'Reset':(reset,1),'FetchReady':(fetch_ready,1),
                'FetchError':(int(state['FetchAddress'] in self.case.get('fetch_faults',[])),1),
                'FetchData':((self.reference.rom.get(state['FetchAddress'],0) if state['Phase']==0 else (0xdeadbeef ^ self.cycles)),32),
                'MemoryReady':(ready,1),'MemoryError':(fault,1),'DeviceReady':(ready,1),'DeviceError':(fault,1),
                'MemoryReadData':(self.word(state['MemoryAddress']),32),'Event':(event,1)}
    def boundary(self,pre,post,stimuli):
        r=self.reference;plan=self.plan;p=values(pre);q=values(post);reset=bool(stimuli['Reset'][0]);event=stimuli['Event'][0]
        self.equal(len(registers(post)),32,'native register bank size');self.equal(registers(post)[0],0,'x0')
        if reset:
            self.equal(p['FetchValid'],0,'fetch suppressed by reset');self.equal(p['BusValid'],0,'bus suppressed by reset');self.equal(p['MemoryValid'],0,'memory suppressed by reset')
        else:
            if p['FetchValid']:
                self.equal(p['FetchAddress'],r.pc,'fetch address')
            if p['BusValid']:
                require(plan['request'] is not None,f"{self.case['name']}: unexpected bus request before permitted access")
                expected=plan['request']
                self.equal(p['BusAddress'],expected['address'],'bus address');self.equal(p['BusWrite'],int(expected['write']),'bus direction');self.equal(p['BusMask'],expected['mask'],'byte mask')
                if expected['write']:self.equal(p['BusWriteData'],expected['data'],'positioned write data')
                identity=(p['BusAddress'],p['BusWrite'],p['BusMask'],p['BusWriteData'] if p['BusWrite'] else 0)
                if self.stalled is not None:self.equal(identity,self.stalled,'stable stalled request')
                self.stalled=identity if not p['BusReady'] else None
                if not p['BusReady']:self.waits+=1
                self.bus_trace.append(dict(cycle=self.cycles,pc=r.pc,address=p['BusAddress'],write=p['BusWrite'],mask=p['BusMask'],data=p['BusWriteData'] if p['BusWrite'] else 0,ready=p['BusReady'],error=p['BusError']))
            elif self.stalled is not None:
                raise Mismatch('RV32_NATIVE_MISMATCH stalled request disappeared without acceptance/reset')
        accepted=bool(p['BusAccepted'])
        if accepted:
            require(not reset and plan['request'] is not None,'unexpected or reset bus acceptance')
            expected=plan['request'];failed=plan['event']['trap'] is not None
            self.equal(p['BusError'],int(failed),'response error')
            raw=r.device.read(expected['address'],expected['mask']) if expected['region']=='device' else r.word(expected['address'])
            if not failed and not expected['write']:self.equal(p['BusReadData'],raw,'independent read response')
            r.accept(plan,raw);self.accepts.append(dict(pc=r.pc,**expected,error=int(failed)))
        # The memory environment commits only actual native target handshakes.
        if p['MemoryValid'] and stimuli['MemoryReady'][0] and not stimuli['MemoryError'][0]:
            require(accepted and not p['BusError'],'memory effect without matching native master acceptance')
            if p['MemoryWrite']:
                for lane in range(4):
                    if p['MemoryMask']&(1<<lane):self.host_memory[p['MemoryAddress']+lane]=(p['MemoryWriteData']>>(8*lane))&255
                self.writes+=1
            else:self.reads+=1
        r.device.edge(reset=reset,valid=p['BusValid'],accepted=accepted,error=p['BusError'],address=p['BusAddress'],write=p['BusWrite'],mask=p['BusMask'],data=p['BusWriteData'],event=event)
        self.equal(q['StationPending'],int(r.device.pending),'station occupancy');self.equal(q['StationData'],r.device.data,'station data');self.equal(q['Sticky'],r.device.sticky,'hardware-set/W1C');self.equal(q['ArmedState'],int(r.device.armed),'bus rearming')
        if reset:
            r.reset();self.plan=r.plan();self.stalled=None;self.trap=None
            self.equal(q['PC'],0,'reset PC');self.equal(registers(post),[0]*32,'reset registers');self.equal(q['TrapValid'],0,'reset trap');self.equal(q['Retired'],0,'no retirement on reset');return
        if q['Retired']:
            e=plan['event'];require(not e['trap'],self.case['name']+': faulting instruction retired')
            self.equal(q['RetirePC'],e['pc'],'retirement PC');self.equal(q['RetireInstruction'],plan['word'],'retired word');self.equal(q['RetireNextPC'],e['next_pc'],'next PC')
            self.equal(q['RetireWrite'],int(e['rd'] is not None),'register write enable');self.equal(q['RetireDestination'],e['rd'][0] if e['rd'] else 0,'write destination')
            if e['rd']:self.equal(q['RetireData'],e['rd'][1],'write value')
            self.equal(q['RetireFence'],int(plan['name']=='FENCE'),'fence completion')
            r.commit(plan);self.equal(q['PC'],r.pc,'architectural PC');self.equal(registers(post),r.registers,'architectural registers')
            self.plan=r.plan()
        elif q['TrapValid']:
            e=plan['event'];require(e['trap'] is not None,self.case['name']+': unexpected trap '+str(q['TrapCause']))
            trap=e['trap'];self.equal(q['TrapCause'],TRAP_CODES[trap['cause']],'precise trap cause');self.equal(q['TrapPC'],r.pc,'faulting PC');self.equal(q['PC'],r.pc,'uncommitted PC');self.equal(q['TrapHasAddress'],int(trap['address'] is not None),'fault-address validity')
            self.equal(q['TrapAddress'],trap['address'] if trap['address'] is not None else 0,'fault address');self.equal(registers(post),r.registers,'no register side effect on trap')
            self.trap=dict(cause=trap['cause'],pc=r.pc,address=trap['address'])
        else:
            self.equal(q['PC'],r.pc,'PC holds until commit');self.equal(registers(post),r.registers,'registers hold until commit')
    def execute(self):
        state=self.initial();held=0
        for self.cycles in range(self.case.get('max_cycles',2000)):
            stimulus=self.stimuli(values(state));self.native.step(stimulus)
            edge=self.native.step({'Clock':(1,1)});self.boundary(edge['pre'],edge['post'],stimulus);state=edge['post']
            if not self.trap:held=0
            if self.trap:
                held+=1
                if held>=4 and ('reset_phase' not in self.case or self.reset_done):break
            if self.case.get('stop_after') and len(self.reference.commits)>=self.case['stop_after'] and ('reset_phase' not in self.case or self.reset_done):break
        else:raise Mismatch('RV32_NATIVE_MISMATCH no bounded completion: '+self.case['name'])
        self.native.call('finish')
        self.equal(self.host_memory,self.reference.memory,'complete externally visible memory')
        self.equal(self.writes,self.reference.memory_writes,'exact count of external writes')
        require('reset_phase' not in self.case or self.reset_done,'required reset phase not reached')
        if self.case.get('golden'):
            expected=json.loads((HERE.parent/'lp02-program-oracle/expectations.json').read_text())['evidence']
            self.equal(self.reference.commits,[int(x,16) for x in expected['pcs']],'fixed book program commit sequence')
            for name,value in expected['registers'].items():self.equal(self.reference.registers[int(name[1:])],int(value,16),'fixed '+name)
            self.equal(self.host_memory.get(0x10000000,0),int(expected['ram_byte_10000000'],16),'fixed RAM byte')
            self.equal(self.reference.device.outputs,[int(x,16) for x in expected['output_values']],'fixed station outputs')
            self.equal(self.writes,1,'exactly one RAM store');self.equal(self.waits,2,'two actual wait cycles')
        return dict(name=self.case['name'],cycles=self.cycles+1,checks=self.checks,retirements=len(self.reference.commits),instructions=self.reference.instructions,
                    busAcceptances=len(self.accepts),memoryWrites=self.writes,memoryReads=self.reads,waitCycles=self.waits,inputTransfers=len(self.reference.device.inputs),outputTransfers=len(self.reference.device.outputs),trap=self.trap,resets=self.reset_count)
