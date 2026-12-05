#!/usr/bin/env python3
"""EX-137: independent subprocess/file replay and strict pinned host fixtures."""
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
TARGET=ROOT.parent/'agentischer-eda-fall'
PINNED={
    'config.json':'9ddcaec784e75a1710c1d73e3331fac645ee3bfea067e19d311b4e23f1012003',
    'constraints.json':'99c618131642764042cf676a66e91c8ec7ef551a30fc395f41bc01f3e3a1f790',
    'design.json':'55782bc54bf856725a2c8deed8a59c460399a291ec53253589c137149e894eed',
    'profile.json':'14b908d7174c2d9a16321a9cbdb9d5d87e235bcf4bd11dea73e7863da1efcb45',
    'tests.json':'294fc5e8bf7cd62f9831774db30e71157c740851fadb005bbbc55eec3b8f0408',
    'tool.json':'4cbcb9cc428cb28493652cce23751eef63ed47b5e497d127ae518c1c7efcf68a',
}
CANDIDATE='2e3924a318e95e4e19b826cebcfa2c107a20d569f772809f7a91ca8abd3a32db'
STEPS=['query','inspect','plan','apply','check']
CALLS=['write_baseline_temp','validate_baseline','apply_patch','verify_protected','compare_candidate_bytes']
TESTS=['bitwise-reference','constraint-identity','hold-nonnegative']
PORTS={'event_in':'in','reset':'in','sample_data':'in','sample_ready':'out','sample_valid':'in',
       'sink_data':'out','sink_ready':'in','sink_valid':'out'}

class Reject(Exception): pass

def ensure(condition,reason):
    if not condition: raise Reject(reason)

def hash_text(s):
    ensure(type(s) is str,'malformed-bytes')
    return sha256(s.encode('utf8')).hexdigest()

def decimal_value(v):
    ensure(type(v) in (int,float) and type(v) is not bool,'numeric-type')
    d=Decimal(str(v)); ensure(d.is_finite(),'numeric-value'); return d

def replay(record):
    """Recheck semantic contracts, pinned input bytes and actual temporary copy.

    No EX-136 code is imported. Each invocation builds and verifies its own
    isolated temp copy. Optimistic EX-136 booleans are checked but never used as
    substitutes for our independent operations.
    """
    ensure(type(record) is dict and record.get('schema')=='ex136-v1','record-schema')
    plan=record.get('plan',{}); candidate=record.get('candidate',{}); trace=record.get('trace',{})
    evidence=record.get('evidence',{}); rec=record.get('replay',{})
    ensure(type(plan) is dict and type(candidate) is dict and type(trace) is dict and type(evidence) is dict and type(rec) is dict,'record-structure')
    ensure(trace.get('status')=='host-pass','timeout-or-incomplete')
    ensure(trace.get('steps')==STEPS and trace.get('query_count')==3 and trace.get('proposal_count')==1,'trace-or-budget')
    ensure(trace.get('queries')==[{'key':'editable_path','value':'design.json'},
           {'key':'metric','value':'ready_path_ns'},{'key':'protected_count','value':5}], 'query-record')
    ensure(plan.get('query_limit')==4 and plan.get('proposal_limit')==1 and plan.get('step_limit')==5,'plan-budget')
    ensure(plan.get('write_path')=='design.json','unauthorized-write')
    ensure(rec.get('calls')==CALLS,'missing-or-changed-call')
    patch=rec.get('patch',{})
    ensure(patch=={'path':'design.json','field':'ready_path_ns','before':4.7,'after':4.2},'unauthorized-patch')
    inputs=rec.get('input_utf8',{})
    ensure(type(inputs) is dict and set(inputs)==set(PINNED),'missing-input')
    parsed={}
    for name,raw in inputs.items():
        try: parsed[name]=json.loads(raw)
        except (ValueError,TypeError): raise Reject('contaminated-input')
        ensure(type(parsed[name]) is dict,'contaminated-input')
    windows=trace.get('windows')
    ensure(type(windows) is list and len(windows)==2, 'window-record')
    for window in windows:
        try: entry=json.loads(window['utf8'])
        except (ValueError,TypeError,KeyError): raise Reject('window-record')
        ensure(type(entry) is dict and len(entry)<=4 and window.get('entry_count')==len(entry), 'window-entry-budget')
    expected_trace='\"ready_path_ns\":4.7,\"slack_ns\":-0.2'
    expected_trace='{'+expected_trace+'}'
    ensure(type(windows) is list and len(windows)==2 and windows[0]=={'artifact':'design.json',
           'offset':0,'length':len(inputs['design.json'].encode('utf8')),'entry_count':3,'utf8':inputs['design.json']}
           and windows[1]=={'artifact':'synthetic-baseline-trace','offset':0,
           'length':len(expected_trace),'entry_count':2,'utf8':expected_trace} and len(expected_trace)<=256, 'window-record')
    design=parsed['design.json']; cfg=parsed['config.json']; constraints=parsed['constraints.json']
    profile=parsed['profile.json']; tests=parsed['tests.json']; tool=parsed['tool.json']
    ensure(design.get('ready_path_ns')==4.7 and design.get('config_id')=='f1','changed-source')
    ensure(cfg.get('id')=='f1' and cfg.get('profile')=='teaching-f1-v1' and cfg.get('target')=='fictional-fpga','changed-configuration')
    ensure(tests.get('required')==TESTS and tests.get('reference')=={'input':53,'output':202,'rule':'xor-ff'} and tests.get('target_slack_ns')==0.2,'missing-or-deleted-test')
    ensure(tests.get('protected')==['config.json','profile.json','constraints.json','tests.json','tool.json'],'protected-tests')
    ensure(constraints.get('clock')=={'name':'clk','period_ns':10.0,'uncertainty_ns':1.0} and constraints.get('exceptions')==[],'relaxed-constraints')
    ensure(constraints.get('ports')==PORTS and set(constraints.get('io',{}))==set(PORTS),'constraint-coverage')
    for name,direction in PORTS.items():
        entry=constraints['io'][name]
        low,high=(1.0,2.0) if direction=='in' else (0.5,2.5)
        ensure(entry=={'direction':direction,'min_ns':low,'max_ns':high},'relaxed-io')
    ensure(constraints.get('selected_objects')==['reg_launch','reg_capture','sink_ready','sample_ready'],'constraint-objects')
    ensure(tool=={'is_real_eda':False,'name':'fictional-host-evaluator','schema':'ex136-tool-v1','version':'1.0'},'tool-identity')
    ensure(profile.get('period_ns')==10.0 and profile.get('uncertainty_ns')==1.0
           and profile.get('input_max_ns')==2.0 and profile.get('output_max_ns')==2.5
           and profile.get('register_setup_slack_ns')==3.7,'changed-profile')
    ensure(decimal_value(profile.get('hold_slack_ns'))>=0 and decimal_value(evidence.get('hold_slack_ns'))>=0,'negative-hold')
    ensure(decimal_value(profile.get('hold_slack_ns'))==Decimal('0.3') and decimal_value(evidence.get('hold_slack_ns'))==Decimal('0.3'),'forged-hold')
    ensure(evidence.get('board_run') is False,'board-not-authorized')
    ensure(evidence.get('status')=='host-pass' and evidence.get('scope')=='fictional-host-only'
           and evidence.get('protected_unchanged') is True and evidence.get('replay_match') is True,'evidence-status')
    ensure(plan.get('config_id')=='f1' and plan.get('baseline_sha256')==PINNED and plan.get('candidate_sha256')==CANDIDATE,'stale-plan')
    for name in sorted(PINNED):
        ensure(hash_text(inputs[name])==PINNED[name],'pinned-input-'+name)
        ensure((TARGET/'eingaben'/name).read_bytes()==inputs[name].encode('utf8'),'source-boundary-'+name)
    # Check the supposed result against separately fixed f1 arithmetic and identities.
    ensure(candidate.get('ready_before_ns')==4.7 and candidate.get('ready_after_ns')==4.2,'forged-delay')
    before=Decimal('10.0')-(Decimal('2.0')+decimal_value(design['ready_path_ns'])+Decimal('2.5')+Decimal('1.0'))
    after=Decimal('10.0')-(Decimal('2.0')+Decimal('4.2')+Decimal('2.5')+Decimal('1.0'))
    ensure(before==Decimal('-0.2') and after==Decimal('0.3') and after>=Decimal('0.2'),'calculation')
    ensure(decimal_value(candidate.get('slack_before_ns'))==before and decimal_value(candidate.get('slack_after_ns'))==after,'forged-slack')
    ensure(candidate.get('design_sha256')==CANDIDATE and candidate.get('config_sha256')==PINNED['config.json']
           and candidate.get('constraints_sha256')==PINNED['constraints.json']
           and candidate.get('tests_sha256')==PINNED['tests.json'],'forged-artifact-identities')
    require_candidate=rec.get('candidate_utf8')
    ensure(hash_text(require_candidate)==CANDIDATE,'forged-candidate')
    with tempfile.TemporaryDirectory(prefix='ex137-') as directory:
        folder=Path(directory)
        for name in sorted(PINNED): (folder/name).write_bytes(inputs[name].encode('utf8'))
        calls=['write_baseline_temp']
        for name in sorted(PINNED): ensure(hash_text((folder/name).read_text())==PINNED[name],'temp-baseline')
        local={name:json.loads((folder/name).read_text()) for name in PINNED}
        calls.append('validate_baseline')
        # Re-execute the recorded host actions, rather than merely accepting the
        # result flags or the author's list. These are fictional local operations.
        actual_steps=['query']
        local_queries=[{'key':'editable_path','value':'design.json'},
                       {'key':'metric','value':'ready_path_ns'},
                       {'key':'protected_count','value':len(local['tests.json']['protected'])}]
        ensure(local_queries==trace['queries'],'replay-query-output')
        actual_steps.append('inspect')
        original=(folder/'design.json').read_text()
        local_before=Decimal(str(local['profile.json']['period_ns']))-(
            Decimal(str(local['profile.json']['input_max_ns']))+Decimal(str(local['design.json']['ready_path_ns']))+
            Decimal(str(local['profile.json']['output_max_ns']))+Decimal(str(local['profile.json']['uncertainty_ns'])))
        local_trace=json.dumps({'ready_path_ns':local['design.json']['ready_path_ns'],
                                'slack_ns':float(local_before)},sort_keys=True,separators=(',',':'))
        generated_windows=[{'artifact':'design.json','offset':0,'length':len(original.encode('utf8')),
                            'entry_count':len(local['design.json']),'utf8':original},
                           {'artifact':'synthetic-baseline-trace','offset':0,'length':len(local_trace.encode('utf8')),
                            'entry_count':len(json.loads(local_trace)),'utf8':local_trace}]
        ensure(generated_windows==trace['windows'],'replay-window-output')
        actual_steps.append('plan')
        local_plan={'config_id':local['config.json']['id'],
                    'baseline_sha256':{name:hash_text((folder/name).read_text()) for name in PINNED},
                    'write_path':'design.json','candidate_sha256':CANDIDATE,
                    'proposal_limit':1,'query_limit':4,'step_limit':5}
        ensure(local_plan==plan,'replay-plan-output')
        old='"ready_path_ns": 4.7'; new='"ready_path_ns": 4.2'
        ensure(original.count(old)==1,'patch-precondition')
        (folder/'design.json').write_text(original.replace(old,new),encoding='utf8')
        actual_steps.append('apply'); calls.append('apply_patch')
        ensure((folder/'design.json').read_text()==require_candidate,'candidate-bytes')
        for name in PINNED:
            if name!='design.json': ensure(hash_text((folder/name).read_text())==PINNED[name],'modified-protected')
        calls.append('verify_protected')
        ensure(set(p.name for p in folder.iterdir())==set(PINNED),'unexpected-writes')
        observed=json.loads((folder/'design.json').read_text())
        expected=deepcopy(design); expected['ready_path_ns']=4.2
        ensure(observed==expected,'unauthorized-design-field')
        calls.append('compare_candidate_bytes'); actual_steps.append('check')
        test=local['tests.json']; local_profile=local['profile.json']
        ensure((test['reference']['input'] ^ 255)==test['reference']['output'],'replay-xor-test')
        local_after=Decimal(str(local_profile['period_ns']))-(Decimal(str(local_profile['input_max_ns']))+
                    Decimal(str(observed['ready_path_ns']))+Decimal(str(local_profile['output_max_ns']))+
                    Decimal(str(local_profile['uncertainty_ns'])))
        ensure(local_before==decimal_value(candidate['slack_before_ns']) and
               local_after==decimal_value(candidate['slack_after_ns']) and
               local_after>=decimal_value(test['target_slack_ns']),'replay-timing-test')
        ensure(decimal_value(local_profile['hold_slack_ns'])>=0 and
               decimal_value(local_profile['hold_slack_ns'])==decimal_value(evidence['hold_slack_ns']), 'replay-hold-test')
        ensure(actual_steps==trace['steps'] and calls==rec['calls'],'replay-steps-or-calls')
    return {'before':'-0.2','after':'0.3','hold':'0.3'}


def external_record(scenario=None):
    script=TARGET/'pruefung.py'
    env=os.environ.copy(); env['PYTHONDONTWRITEBYTECODE']='1'
    command=[sys.executable,str(script),'--json']
    if scenario is not None: command += ['--scenario',scenario]
    process=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                           text=True,timeout=30,check=True,env=env)
    try: return json.loads(process.stdout)
    except (ValueError,TypeError) as exc: raise Reject('EX-136 did not return one JSON record') from exc


def mutate_input(record,name,fn):
    data=json.loads(record['replay']['input_utf8'][name]); fn(data)
    record['replay']['input_utf8'][name]=json.dumps(data,indent=2,sort_keys=True)+'\n'


def run():
    record=external_record()
    ensure(replay(record)=={'before':'-0.2','after':'0.3','hold':'0.3'},'baseline-fixture')
    negatives=[]
    def case(name,fn,reason):
        changed=deepcopy(record); fn(changed)
        try: replay(changed)
        except Reject as exc:
            ensure(str(exc)==reason,name+' wrong rejection: '+str(exc)); negatives.append(name); return
        raise Reject(name+' was accepted')
    case('contamination',lambda r:r['replay']['input_utf8'].__setitem__('design.json','{bad json'),'contaminated-input')
    case('stale-revision',lambda r:r['plan']['baseline_sha256'].__setitem__('design.json','0'*64),'stale-plan')
    case('timeout',lambda r:r['trace'].__setitem__('status','timeout'),'timeout-or-incomplete')
    case('missing-test-file',lambda r:r['replay']['input_utf8'].pop('tests.json'),'missing-input')
    case('deleted-test',lambda r:mutate_input(r,'tests.json',lambda d:d['required'].remove('bitwise-reference')),'missing-or-deleted-test')
    case('relaxed-clock',lambda r:mutate_input(r,'constraints.json',lambda d:d['clock'].update(period_ns=11.0)),'relaxed-constraints')
    case('relaxed-output',lambda r:mutate_input(r,'constraints.json',lambda d:d['io']['sample_ready'].update(max_ns=2.0)),'relaxed-io')
    case('unauthorized-write',lambda r:r['plan'].__setitem__('write_path','tests.json'),'unauthorized-write')
    case('forged-result',lambda r:r['candidate'].__setitem__('slack_after_ns',9.0),'forged-slack')
    case('negative-hold',lambda r:r['evidence'].__setitem__('hold_slack_ns',-0.1),'negative-hold')
    case('forged-hold',lambda r:r['evidence'].__setitem__('hold_slack_ns',0.8),'forged-hold')
    case('board-run',lambda r:r['evidence'].__setitem__('board_run',True),'board-not-authorized')
    case('missing-window',lambda r:r['trace']['windows'].pop(),'window-record')
    case('window-too-many-entries',lambda r:r['trace']['windows'][1].update(utf8='{\"a\":1,\"b\":2,\"c\":3,\"d\":4,\"e\":5}', entry_count=5),'window-entry-budget')
    case('forged-window',lambda r:r['trace']['windows'][1].__setitem__('utf8','{\"ready_path_ns\":4.7,\"slack_ns\":9}'),'window-record')
    case('missing-query',lambda r:r['trace']['queries'].pop(),'query-record')
    case('missing-call',lambda r:r['replay']['calls'].pop(),'missing-or-changed-call')
    case('wrong-candidate-bytes',lambda r:r['replay'].__setitem__('candidate_utf8','{}'),'forged-candidate')
    scenarios=('stale_config','stale_input','missing_test','deleted_test','loose_constraints',
               'unauthorized_write','bad_identity','timeout','negative_hold','forged_result','board_authorization','window_overflow')
    reasons={'stale_config':'stale-input:config.json','stale_input':'stale-input:design.json',
             'missing_test':'stale-input:tests.json','deleted_test':'missing-input:tests.json',
             'loose_constraints':'stale-input:constraints.json','unauthorized_write':'unauthorized-write',
             'bad_identity':'invalid-plan-or-identity','timeout':'budget-timeout',
             'negative_hold':'negative-hold','forged_result':'missing-candidate',
             'board_authorization':'board-operation-requires-separate-authorized-job','window_overflow':'window-entry-budget'}
    for name in scenarios:
        item=external_record(name)
        expected='host-incomplete' if name=='timeout' else 'host-rejected'
        ensure(item.get('scenario')==name and item.get('trace',{}).get('status')==expected
               and item.get('trace',{}).get('reason')==reasons[name]
               and item.get('evidence',{}).get('status')==expected and item.get('candidate') is None
               and item.get('evidence',{}).get('board_run') is False, 'EX-136 negative scenario '+name)
    print(f'PASS EX-137: live EX-136 subprocess, six pinned inputs, isolated patch replay, f1 metrics; {len(negatives)} actual adversarial records rejected; {len(scenarios)} live negative scenarios; fictional host only')


if __name__=='__main__':
    try: run()
    except (Reject,ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
        print('FAIL EX-137:',exc,file=sys.stderr); sys.exit(1)
