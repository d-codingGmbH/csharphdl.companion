#!/usr/bin/env python3
"""EX-138 bounded integrative host case; expected values are separately fixed."""
import copy, json, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
M=0xffffffff
class Reject(Exception): pass

def require(ok,msg):
    if not ok: raise Reject(msg)

def sext(v,bits): return v-(1<<bits) if v & (1<<(bits-1)) else v

def decode(word,kind):
    w=int(word,16); op=w&127; f3=(w>>12)&7; rd=(w>>7)&31; rs1=(w>>15)&31; rs2=(w>>20)&31
    if kind=='I': return {'opcode':op,'rd':rd,'rs1':rs1,'funct3':f3,'immediate':sext(w>>20,12)}
    if kind=='S': return {'opcode':op,'rs1':rs1,'rs2':rs2,'funct3':f3,'immediate':sext(((w>>25)<<5)|((w>>7)&31),12)}
    if kind=='B':
        i=((w>>31)&1)<<12|((w>>7)&1)<<11|((w>>25)&63)<<5|((w>>8)&15)<<1
        return {'opcode':op,'rs1':rs1,'rs2':rs2,'funct3':f3,'immediate':sext(i,13)}
    if kind=='J':
        i=((w>>31)&1)<<20|((w>>12)&255)<<12|((w>>20)&1)<<11|((w>>21)&1023)<<1
        return {'opcode':op,'rd':rd,'immediate':sext(i,21)}
    raise ValueError('unknown format')

def numbers(spec,bug=False):
    a=int(spec['a_u32'],16); b=int(spec['b_u32'],16); byte=int(spec['byte'],16)
    signed=sext(a,32)<sext(b,32)
    if bug: signed=a<b
    return {'signed_less':signed,'unsigned_less':a<b,'lb':f'{sext(byte,8)&M:08X}','lbu':f'{byte:08X}'}

def branch(pc,disp,taken,bug=False):
    pc=int(pc,16); target=(pc+disp)&M
    if taken and target%4 and not bug: return {'pc':f'{pc:08X}','trap':'instruction-address-misaligned','fault_address':f'{target:08X}','rd':None}
    return {'pc':f'{(target if taken else pc+4)&M:08X}','trap':None,'fault_address':None,'rd':None}

def jump_and_later_fetch(pc,disp,fetch_pc,fetch_disp,target,bug=None):
    pc=int(pc,16); link=(pc+(8 if bug=='link' else 4))&M; after=(pc+disp)&M
    require(after%4==0,'invalid jump test input')
    jump={'pc':f'{after:08X}','trap':None,'fault_address':None,'rd':f'{link:08X}'}
    target=int(target,16); fetch_pc=int(fetch_pc,16); fetch_target=(fetch_pc+fetch_disp)&M
    # Independent second jump: aligned target outside ROM; its own link is committed.
    require(fetch_pc==0xfffc and fetch_target==target==0x10000,'unexpected fetch case')
    fetch_link=(fetch_pc+4)&M
    commit={'pc':f'{target:08X}','trap':None,'fault_address':None,'rd':f'{fetch_link:08X}'}
    later={'pc':f'{target:08X}','trap':'instruction-access-fault','fault_address':f'{target:08X}','rd':None if bug=='rollback' else f'{fetch_link:08X}'}
    return jump,commit,later

def load_alignment(bug=False):
    if bug: return {'pc':'00000100','trap':None,'fault_address':None,'bus_requests':1}
    return {'pc':'00000100','trap':'load-address-misaligned','fault_address':'10000002','bus_requests':0}

def lanes(spec,bug=False):
    a=int(spec['address'],16); word=int(spec['before_word'],16); v=int(spec['write_byte'],16)
    lane=a&3; mask=1<<lane
    if bug: lane=0
    shift=lane*8; data=v<<shift; updated=(word & ~(255<<shift))|data
    return {'mask':mask,'write_data':f'{data:08X}','after_word':f'{updated:08X}'}

def events(spec,bug=False):
    before=spec['initial']; clear=spec['lane0'] and spec['write_one']
    if spec['reset']: after=0
    elif spec['set_event'] and not bug: after=1
    elif clear: after=0
    else: after=before
    return {'read_before':before,'after':after}

def read_x0(spec,bug=False):
    transfer=bool(spec['output_valid_before']) and not bug
    return {'rd_write':None,'output_transfers':int(transfer),'read_value':spec['output_before'] if transfer else None,'output_valid_after':not transfer}

def order(spec,bug=False):
    w=spec['predecessor_visible_at']; requested=spec['following_requested_at']; done=max(w,requested)
    read=requested if bug else done
    return {'observer':spec['observer'],'events':[['W',w],['R',read]],'fence_completion':done}

def eda(spec,bug=False):
    ready=round(spec['period_ns']-(spec['input_max_ns']+spec['ready_logic_ns']+spec['output_max_ns']+spec['uncertainty_ns']),1)
    complete=all(spec[k] is not None for k in ('input_min_ns','input_max_ns','output_min_ns','output_max_ns'))
    complete=complete and spec['input_min_ns']<=spec['input_max_ns'] and spec['output_min_ns']<=spec['output_max_ns'] if complete else False
    valid=bool(spec['clock_present'] and spec['endpoint_matched'] and not spec['broad_exception'] and complete)
    if bug: valid=True
    return {'ready_slack_ns':ready,'hold_slack_ns':spec['hold_slack_ns'],'eligible':bool(valid and ready>=0 and spec['hold_slack_ns']>=0)}

def project_program(live):
    keys=('pcs','registers','ram_byte_10000000','input_values','output_values','input_transfers','output_transfers','ram_writes','ram_wait_edges','trap','fault')
    projected={k:live[k] for k in keys}
    bus=live['bus_trace']
    selected=[(i,e) for i,e in enumerate(bus) if e.get('address')=='10000000' and e.get('operation')=='write']
    require(len(selected)==3 and [i for i,_ in selected]==list(range(selected[0][0],selected[0][0]+3)),'ram store trace structure')
    projected['ram_store_bus']=[e for _,e in selected]
    return projected

def ex128():
    path=ROOT.parent/'lp02-program-trace'/'check.py'
    result=subprocess.run([sys.executable,str(path),'--json'],check=True,text=True,capture_output=True,timeout=30)
    return json.loads(result.stdout)

def run():
    cases=json.loads((ROOT/'exercises.json').read_text()); want=json.loads((ROOT/'expected-values.json').read_text())
    require(cases.get('schema')=='ex138-assignments-v1' and want.get('schema')=='ex138-expected-v1','schema')
    # The words and expected fields are independently recorded, not generated by the decoder.
    for item in cases['decode']: require(decode(item['word'],item['kind'])==want['decode'][item['id']],'decode '+item['id'])
    require(numbers(cases['numbers'])==want['numbers'],'signed/unsigned')
    ctrl=cases['control']
    require(branch(ctrl['branch_pc'],ctrl['branch_displacement'],True)==want['control']['branch_taken'],'taken misalignment')
    require(branch(ctrl['branch_pc'],ctrl['branch_displacement'],False)==want['control']['branch_not_taken'],'untaken misalignment')
    jump,commit,later=jump_and_later_fetch(ctrl['jump_pc'],ctrl['jump_displacement'],ctrl['fetch_jump_pc'],ctrl['fetch_jump_displacement'],ctrl['fetch_target'])
    require(jump==want['control']['jal'] and commit==want['control']['fetch_jump_commit'] and later==want['control']['fetch_after_jump'],'committed jump versus later fetch')
    require(load_alignment()==want['control']['load_misaligned'],'misaligned load')
    require(lanes(cases['lanes'])==want['lanes'],'byte lanes')
    require(events(cases['events'])==want['events'],'W1C')
    require(events({**cases['events'],'set_event':False})==want['events_cases']['clear'],'W1C clear')
    require(events({**cases['events'],'set_event':False,'lane0':False})==want['events_cases']['lane1'],'inactive W1C lane')
    require(events({**cases['events'],'reset':True})==want['events_cases']['reset'],'reset priority')
    require(read_x0(cases['x0'])==want['x0'],'x0 side effect')
    require(order(cases['ordering'])==want['ordering'],'external observer ordering')
    require(eda(cases['eda'])==want['eda'],'fictional timing and gate')
    for change in ({'input_min_ns':None},{'clock_present':False},{'endpoint_matched':False},{'broad_exception':True},{'hold_slack_ns':-0.1}):
        outcome=eda({**cases['eda'],**change})
        require(outcome['ready_slack_ns']==0.3 and outcome['eligible'] is False,'positive setup cannot cure failing gate')
    live=ex128(); require(project_program(live)==want['program'],'live EX-128 projection')
    # Execute a different wrong model/input for each subject; compare its explicit wrong symptom.
    negatives=[
      ('decoder-branch-offset',lambda:decode('FC020CE3','B')['immediate'],-40,-8),
      ('signed-comparison',lambda:numbers(cases['numbers'],True)['signed_less'],False,True),
      ('taken-target-alignment',lambda:branch(ctrl['branch_pc'],2,True,True)['pc'],'00000102','00000100'),
      ('jump-wrong-link',lambda:jump_and_later_fetch(ctrl['jump_pc'],ctrl['jump_displacement'],ctrl['fetch_jump_pc'],ctrl['fetch_jump_displacement'],ctrl['fetch_target'],'link')[0]['rd'],'00000108','00000104'),
      ('later-fetch-incorrect-rollback',lambda:jump_and_later_fetch(ctrl['jump_pc'],ctrl['jump_displacement'],ctrl['fetch_jump_pc'],ctrl['fetch_jump_displacement'],ctrl['fetch_target'],'rollback')[2]['rd'],None,'00010000'),
      ('load-alignment-before-request',lambda:load_alignment(True)['bus_requests'],1,0),
      ('store-byte-lane',lambda:lanes(cases['lanes'],True)['after_word'],'12345680','12348078'),
      ('events-set-clear-priority',lambda:events(cases['events'],True)['after'],0,1),
      ('x0-suppressed-side-effect',lambda:read_x0(cases['x0'],True)['output_transfers'],0,1),
      ('fence-external-order',lambda:order(cases['ordering'],True)['events'],[['W',2],['R',0]],[['W',2],['R',2]]),
      ('missing-input-min-with-positive-slack',lambda:eda({**cases['eda'],'input_min_ns':None},True)['eligible'],True,False),
      ('negative-hold-with-positive-slack',lambda:eda({**cases['eda'],'hold_slack_ns':-0.1})['eligible'],False,True),
      ('broad-exception-with-positive-slack',lambda:eda({**cases['eda'],'broad_exception':True},True)['eligible'],True,False),
      ('unmatched-endpoint-with-positive-slack',lambda:eda({**cases['eda'],'endpoint_matched':False},True)['eligible'],True,False),
    ]
    for name,fn,wrong,expected in negatives:
        got=fn(); require(got==wrong and got!=expected,'mutation '+name)
    # Change the actually received independent process result, not a staged fixture.
    changed=copy.deepcopy(live); changed['registers']['x6']='000000CB'
    require(project_program(changed)!=want['program'],'mutated final register escaped')
    changed=copy.deepcopy(live); changed['pcs'][6]='0000001C'
    require(project_program(changed)!=want['program'],'mutated commit PC escaped')
    changed=copy.deepcopy(live)
    first=next(e for e in changed['bus_trace'] if e.get('address')=='10000000' and e.get('phase')=='stall')
    first['data']='000000CB'
    require(project_program(changed)!=want['program'],'mutated wait-data trace escaped')
    print(f"PASS EX-138: 4 instruction words, 7 integrated topic groups, 14 executed model mutations, 3 received-trace mutations, live EX-128 projection; fictional host only")

if __name__=='__main__':
    try: run()
    except (Reject,ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
        print('FAIL EX-138:',exc,file=sys.stderr); sys.exit(1)
