#!/usr/bin/env python3
"""EX-136: deterministic, isolated, fictional agent case; no actual EDA."""
import argparse, copy, hashlib, json, math, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
FILES=('design.json','config.json','profile.json','constraints.json','tests.json','tool.json')
PROTECTED=('config.json','profile.json','constraints.json','tests.json','tool.json')
STEPS=['query','inspect','plan','apply','check']
REPLAY_CALLS=['write_baseline_temp','validate_baseline','apply_patch','verify_protected','compare_candidate_bytes']
SCENARIOS={'baseline':'host-pass','stale_config':'host-rejected','stale_input':'host-rejected','missing_test':'host-rejected','deleted_test':'host-rejected','loose_constraints':'host-rejected','unauthorized_write':'host-rejected','bad_identity':'host-rejected','window_overflow':'host-rejected','timeout':'host-incomplete','negative_hold':'host-rejected','forged_result':'host-rejected','board_authorization':'host-rejected'}

class Abort(Exception):
    def __init__(self,reason): self.reason=reason; super().__init__(reason)
class Incomplete(Exception): pass

def require(ok,reason):
    if not ok: raise Abort(reason)
def encode(x): return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def sha(data): return hashlib.sha256(data).hexdigest()
def close(a,b): return type(a) in (int,float) and type(b) in (int,float) and math.isfinite(a) and abs(a-b)<1e-9

def load():
    ref=json.loads((ROOT/'expected.json').read_text())
    require(ref.get('schema')=='ex136-pinned-reference-v1','reference-schema')
    data={n:(ROOT/'inputs'/n).read_bytes() for n in FILES}
    return ref,data

def make_plan(ref):
    return {'config_id':'f1','baseline_sha256':copy.deepcopy(ref['baseline_sha256']),
            'write_path':'design.json','candidate_sha256':ref['candidate_sha256'],
            'proposal_limit':1,'query_limit':4,'step_limit':5}

def validate_plan(plan,ref):
    require(plan==make_plan(ref),'invalid-plan-or-identity')
    require(set(plan['baseline_sha256'])==set(FILES),'input-inventory')
    require(all(isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v) for v in plan['baseline_sha256'].values()),'invalid-hash')

def write_initial(directory,data):
    for n in FILES: (directory/n).write_bytes(data[n])

def check_initial(directory,plan):
    for n in FILES:
        path=directory/n
        require(path.is_file(),'missing-input:'+n)
        require(sha(path.read_bytes())==plan['baseline_sha256'][n],'stale-input:'+n)

def values(directory):
    try: return {n:json.loads((directory/n).read_bytes()) for n in FILES}
    except (OSError,UnicodeError,json.JSONDecodeError) as exc: raise Abort('malformed-input') from exc

def validate_semantics(d):
    cfg=d['config.json']; profile=d['profile.json']; con=d['constraints.json']; tests=d['tests.json']; tool=d['tool.json']; design=d['design.json']
    require(cfg=={'schema':'ex136-config-v1','id':'f1','profile':'teaching-f1-v1','target':'fictional-fpga','clock':'clk'},'config')
    require(profile=={'schema':'ex136-profile-v1','id':'teaching-f1-v1','period_ns':10.0,'uncertainty_ns':1.0,'input_max_ns':2.0,'output_max_ns':2.5,'hold_slack_ns':0.3,'register_setup_slack_ns':3.7},'profile')
    require(design.get('schema')=='ex136-design-v1' and design.get('config_id')=='f1' and close(design.get('ready_path_ns'),4.7),'design')
    ports={'reset':'in','sample_valid':'in','sample_data':'in','sink_ready':'in','event_in':'in','sample_ready':'out','sink_valid':'out','sink_data':'out'}
    require(con.get('schema')=='ex136-constraints-v1' and con.get('clock')=={'name':'clk','period_ns':10.0,'uncertainty_ns':1.0} and con.get('ports')==ports and con.get('exceptions')==[] and con.get('selected_objects')==['reg_launch','reg_capture','sink_ready','sample_ready'],'constraints')
    require(set(con.get('io',{}))==set(ports),'io-coverage')
    for port,direction in ports.items():
        expected={'direction':direction,'min_ns':1.0 if direction=='in' else 0.5,'max_ns':2.0 if direction=='in' else 2.5}
        require(con['io'][port]==expected,'io-constraint:'+port)
    require(tests=={'schema':'ex136-tests-v1','config_id':'f1','reference':{'input':53,'output':202,'rule':'xor-ff'},'protected':list(PROTECTED),'required':['bitwise-reference','constraint-identity','hold-nonnegative'],'target_slack_ns':0.2},'test-inventory')
    require(tool=={'schema':'ex136-tool-v1','name':'fictional-host-evaluator','version':'1.0','is_real_eda':False},'tool')

def apply_patch(directory,patch,plan):
    require(patch=={'path':'design.json','field':'ready_path_ns','before':4.7,'after':4.2} and plan['write_path']=='design.json','unauthorized-write')
    path=directory/'design.json'; obj=json.loads(path.read_bytes())
    require(close(obj.get('ready_path_ns'),4.7),'stale-design')
    obj['ready_path_ns']=4.2
    path.write_bytes(encode(obj))

def verify_protected(directory,plan):
    for n in PROTECTED:
        require((directory/n).is_file(),'missing-protected:'+n)
        require(sha((directory/n).read_bytes())==plan['baseline_sha256'][n],'protected-changed:'+n)

def replay(plan,input_utf8,patch,expected_candidate):
    calls=[]
    with tempfile.TemporaryDirectory(prefix='ex136-replay-') as name:
        path=Path(name); data={k:v.encode('utf-8') for k,v in input_utf8.items()}
        require(set(data)==set(FILES),'replay-inputs')
        write_initial(path,data); calls.append('write_baseline_temp')
        check_initial(path,plan); validate_semantics(values(path)); calls.append('validate_baseline')
        apply_patch(path,patch,plan); calls.append('apply_patch')
        verify_protected(path,plan); calls.append('verify_protected')
        result=(path/'design.json').read_bytes()
        require(result==expected_candidate and sha(result)==plan['candidate_sha256'],'replay-candidate')
        calls.append('compare_candidate_bytes')
    require(calls==REPLAY_CALLS,'replay-calls')
    return calls

def make_result(scenario,ref,data):
    plan=make_plan(ref); patch={'path':'design.json','field':'ready_path_ns','before':4.7,'after':4.2}
    trace={'status':'host-incomplete','steps':[],'query_count':0,'proposal_count':0}
    result={'schema':'ex136-v1','scenario':scenario,'plan':plan,'candidate':None,'trace':trace,
            'evidence':{'status':'host-incomplete','scope':'fictional-host-only','board_run':False,'hold_slack_ns':None,'protected_unchanged':False,'replay_match':False},'replay':None}
    try:
        with tempfile.TemporaryDirectory(prefix='ex136-apply-') as name:
            path=Path(name); write_initial(path,data)
            trace['steps'].append('query')
            capabilities={'editable_path':'design.json','metric':'ready_path_ns','protected_count':len(PROTECTED)}
            queries=[{'key':key,'value':capabilities[key]} for key in ('editable_path','metric','protected_count')]
            trace['queries']=queries; trace['query_count']=len(queries)
            require(trace['query_count']<=plan['query_limit'],'query-budget')
            trace['steps'].append('inspect')
            design_bytes=(path/'design.json').read_bytes()
            design_window=design_bytes[:256]
            observed_design=json.loads(design_window); observed_profile=json.loads((path/'profile.json').read_bytes())
            observed_slack=observed_profile['period_ns']-(observed_profile['input_max_ns']+observed_design['ready_path_ns']+observed_profile['output_max_ns']+observed_profile['uncertainty_ns'])
            metric_window=json.dumps({'ready_path_ns':observed_design['ready_path_ns'],'slack_ns':round(observed_slack,1)},sort_keys=True,separators=(',',':'))
            if scenario=='window_overflow':
                overflowing=dict(observed_design); overflowing.update(extra_a=1,extra_b=2)
                design_window=encode(overflowing)
            trace['windows']=[{'artifact':'design.json','offset':0,'length':len(design_window),'entry_count':len(json.loads(design_window)),'utf8':design_window.decode('utf-8')},
                              {'artifact':'synthetic-baseline-trace','offset':0,'length':len(metric_window.encode('utf-8')),'entry_count':len(json.loads(metric_window)),'utf8':metric_window}]
            require(len(trace['windows'])<=plan['query_limit'] and all(w['length']<=256 for w in trace['windows']),'window-byte-budget')
            require(all(w['entry_count']<=4 for w in trace['windows']),'window-entry-budget')
            trace['steps'].append('plan'); trace['proposal_count']=1
            require(trace['proposal_count']<=plan['proposal_limit'],'proposal-budget')
            if scenario=='bad_identity': plan['config_id']='wrong-config'
            if scenario=='unauthorized_write': patch['path']='constraints.json'
            if scenario=='stale_config':
                x=json.loads((path/'config.json').read_bytes()); x['id']='stale'; (path/'config.json').write_bytes(encode(x))
            if scenario=='stale_input':
                x=json.loads((path/'design.json').read_bytes()); x['ready_path_ns']=4.6; (path/'design.json').write_bytes(encode(x))
            if scenario=='missing_test':
                x=json.loads((path/'tests.json').read_bytes()); x['required'].remove('bitwise-reference'); (path/'tests.json').write_bytes(encode(x))
            if scenario=='deleted_test': (path/'tests.json').unlink()
            if scenario=='loose_constraints':
                x=json.loads((path/'constraints.json').read_bytes()); x['clock']['period_ns']=12.0; (path/'constraints.json').write_bytes(encode(x))
            validate_plan(plan,ref)
            if scenario=='timeout': raise Incomplete('budget-timeout')
            if scenario=='board_authorization': raise Abort('board-operation-requires-separate-authorized-job')
            check_initial(path,plan); d=values(path); validate_semantics(d)
            trace['steps'].append('apply'); apply_patch(path,patch,plan)
            trace['steps'].append('check'); require(len(trace['steps'])<=plan['step_limit'],'step-budget')
            verify_protected(path,plan)
            if scenario=='forged_result':
                trace['untrusted_claim']='success'
                (path/'design.json').unlink()
            require((path/'design.json').is_file(),'missing-candidate')
            candidate=(path/'design.json').read_bytes()
            require(sha(candidate)==plan['candidate_sha256'],'candidate-identity')
            p=d['profile.json']; tests=d['tests.json']; new=json.loads(candidate)
            before=p['period_ns']-(p['input_max_ns']+d['design.json']['ready_path_ns']+p['output_max_ns']+p['uncertainty_ns'])
            after=p['period_ns']-(p['input_max_ns']+new['ready_path_ns']+p['output_max_ns']+p['uncertainty_ns'])
            hold=-0.1 if scenario=='negative_hold' else p['hold_slack_ns']
            require(hold>=0,'negative-hold')
            require((tests['reference']['input']^0xff)==tests['reference']['output'],'reference-test')
            require(after>=tests['target_slack_ns'] and close(before,-0.2) and close(after,0.3),'timing-target')
            input_utf8={n:data[n].decode('utf-8') for n in FILES}
            calls=replay(plan,input_utf8,patch,candidate)
            result['candidate']={'design_sha256':sha(candidate),'config_sha256':sha((path/'config.json').read_bytes()),'constraints_sha256':sha((path/'constraints.json').read_bytes()),'tests_sha256':sha((path/'tests.json').read_bytes()),'ready_before_ns':4.7,'ready_after_ns':4.2,'slack_before_ns':round(before,1),'slack_after_ns':round(after,1)}
            result['replay']={'input_utf8':input_utf8,'candidate_utf8':candidate.decode('utf-8'),'patch':patch,'calls':calls}
            result['evidence']={'status':'host-pass','scope':'fictional-host-only','board_run':False,'hold_slack_ns':hold,'protected_unchanged':True,'replay_match':True}
            trace['status']='host-pass'
    except Incomplete as e:
        trace['status']='host-incomplete'; trace['reason']=str(e); result['evidence']['status']='host-incomplete'
    except Abort as e:
        trace['status']='host-rejected'; trace['reason']=e.reason; result['evidence']['status']='host-rejected'
    require(trace['status']==SCENARIOS[scenario],f'unexpected scenario outcome {scenario}: {trace}')
    return result

def main():
    parser=argparse.ArgumentParser(description='Fictional host-only bounded agent example')
    parser.add_argument('--json',action='store_true'); parser.add_argument('--scenario',choices=tuple(SCENARIOS),default=None)
    args=parser.parse_args(); ref,data=load()
    if args.scenario is None:
        outputs={k:make_result(k,ref,data) for k in SCENARIOS}
        result=outputs['baseline']
        result['evidence']['negative_cases']={k:outputs[k]['trace']['status'] for k in SCENARIOS if k!='baseline'}
    else: result=make_result(args.scenario,ref,data)
    if args.json: print(json.dumps(result,sort_keys=True,separators=(',',':')))
    else:
        print(f"EX-136 {result['scenario']}: {result['trace']['status']}; fictional host only; board_run=false")
        if args.scenario is None: print(f"PASS: {len(SCENARIOS)-1} rejected or incomplete negative scenarios")

if __name__=='__main__':
    try: main()
    except (Abort,OSError,ValueError,TypeError,KeyError) as exc:
        print('FAIL EX-136:',exc,file=sys.stderr); sys.exit(1)
