#!/usr/bin/env python3
"""Check fictional f1 file bytes, claimed edges and limited semantic consistency."""
import copy, hashlib, json, math, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
GRAPH={
    'source':[], 'eei':[], 'params':[], 'vectors':[], 'exporter':[],
    'hdl':['source','eei','params','vectors','exporter'],
    'constraints':['hdl'], 'synthesis':['hdl','constraints'],
    'timing':['synthesis','constraints'],
    'bitstream':['synthesis','constraints','timing'],
    'board':['bitstream','constraints','vectors'],
    'asic':['synthesis','constraints','timing'],
}

class Reject(Exception): pass

def require(condition, reason):
    if not condition: raise Reject(reason)

def digest(data): return hashlib.sha256(data).hexdigest()
def encode(obj): return (json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def number(x): return type(x) in (int,float) and math.isfinite(x)
def close(a,b): return number(a) and number(b) and abs(a-b)<1e-9

def load():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    reference=json.loads((ROOT/'reference.json').read_text())
    data={}
    for name in GRAPH:
        path=ROOT/'artifacts'/f'{name}.json'
        if path.is_file(): data[name]=path.read_bytes()
    return {'manifest':manifest,'reference':reference,'data':data}

def docs(candidate):
    try: return {name:json.loads(candidate['data'][name]) for name in GRAPH}
    except (UnicodeError,json.JSONDecodeError,KeyError,TypeError) as exc: raise Reject('invalid-json') from exc

def valid_edges(candidate, name, parsed=None):
    parsed=docs(candidate) if parsed is None else parsed
    return parsed[name].get('parents')=={p:digest(candidate['data'][p]) for p in GRAPH[name]}

def semantic(d):
    p=d['params']; h=d['hdl']; s=d['synthesis']; c=d['constraints']; t=d['timing']
    require(p.get('xlen')==32 and p.get('lp01_width')==8 and p.get('core_count') in (1,2),'params')
    require(all(h.get(k)==p[k] for k in ('xlen','lp01_width','core_count')),'hdl-parameter-propagation')
    require(s.get('core_count')==p['core_count'],'synthesis-parameter-propagation')
    require(h.get('kind')=='placeholder-not-compiled-hdl' and s.get('kind')=='fictional-synthesis-description','fictional-kind')
    require(d['eei'].get('isa')=='RV32I 2.1' and d['eei'].get('mmio')=='MMIO-1','eei')
    require(d['vectors'].get('input')=='35' and d['vectors'].get('output')=='CA','reference-vector')
    cl=c.get('clock',{}); ports=c.get('ports',{}); io=c.get('io',{}); objects=c.get('selected_objects',[])
    require(cl.get('name')=='clk' and number(cl.get('period_ns')) and cl['period_ns']>0 and number(cl.get('uncertainty_ns')) and cl['uncertainty_ns']>=0,'clock')
    required={'reset':'in','sample_valid':'in','sample_data':'in','sink_ready':'in','event_in':'in','sample_ready':'out','sink_valid':'out','sink_data':'out'}
    require(ports==required and set(io)==set(required),'port-coverage')
    for name,direction in required.items():
        item=io[name]
        require(item.get('direction')==direction and number(item.get('min_ns')) and number(item.get('max_ns')) and item['min_ns']<=item['max_ns'],'io-delay-coverage')
    require(c.get('exceptions')==[],'exception-policy')
    require(len(objects)==4 and set(objects)=={'reg_launch','reg_capture','sink_ready','sample_ready'},'matched-objects')
    require(t.get('clock')==cl['name'] and close(t.get('period_ns'),cl['period_ns']) and close(t.get('uncertainty_ns'),cl['uncertainty_ns']),'timing-constraint-propagation')
    for kind,port in (('input','sink_ready'),('output','sample_ready')):
        for bound in ('min','max'):
            require(close(t.get(f'{kind}_{bound}_ns'),io[port][f'{bound}_ns']),'timing-io-propagation')
    r=t.get('register_path',{}); x=t.get('ready_path',{}); hold=t.get('hold_path',{})
    require((r.get('start'),r.get('end'))==('reg_launch','reg_capture') and (x.get('start'),x.get('end'))==('sink_ready','sample_ready') and (hold.get('start'),hold.get('end'))==('reg_launch','reg_capture'),'path-object')
    require(all(number(r.get(k)) and r[k]>=0 for k in ('tcq_ns','logic_ns','setup_ns')) and number(r.get('slack_ns')),'register-input')
    require(number(x.get('logic_ns')) and x['logic_ns']>=0 and number(x.get('slack_ns')),'ready-input')
    require(all(number(hold.get(k)) and hold[k]>=0 for k in ('tcq_min_ns','logic_min_ns','hold_ns','uncertainty_ns')) and number(hold.get('slack_ns')),'hold-input')
    reg=cl['period_ns']-(r['tcq_ns']+r['logic_ns']+r['setup_ns']+cl['uncertainty_ns'])
    ready=cl['period_ns']-(t['input_max_ns']+x['logic_ns']+t['output_max_ns']+cl['uncertainty_ns'])
    hslack=hold['tcq_min_ns']+hold['logic_min_ns']-hold['hold_ns']-hold['uncertainty_ns']
    require(close(r['slack_ns'],reg) and close(x['slack_ns'],ready) and close(hold['slack_ns'],hslack),'slack-calculation')
    require(reg>=-1e-9 and ready>=-1e-9 and hslack>=-1e-9,'negative-slack')
    resources=s.get('resources',{})
    require(set(resources)=={'LUT','FF','RAM','DSP'},'resources')
    for item in resources.values():
        used=item.get('used'); capacity=item.get('capacity')
        require(type(used) is int and type(capacity) is int and 0<=used<=capacity and capacity>0,'resource-capacity')
    bit=d['bitstream']; board=d['board']; asic=d['asic']
    require(bit.get('kind')=='fictional-bitstream-plan-not-a-bitstream' and bit.get('status')=='planned' and bit.get('target')=='TBD','bitstream-plan')
    require(board.get('kind')=='fictional-board-plan' and board.get('executed') is False and all(board.get(k)=='TBD' for k in ('pins','voltage','electrical_compatibility','clock','reset','stimuli','observations','bitstream','target')),'board-plan')
    require(asic.get('kind')=='fictional-asic-handoff-plan' and asic.get('released') is False and all(asic.get(k)=='TBD' for k in ('libraries','corners','sdc','dft_scan','power','verification')),'asic-plan')

def verify(candidate):
    m=candidate['manifest']; ref=candidate['reference']; data=candidate['data']
    require(m.get('schema')=='ex132-manifest-v1' and m.get('config')=='f1','manifest')
    require(ref.get('schema')=='ex132-reference-v1' and ref.get('config')=='f1','reference')
    require(set(data)==set(GRAPH) and set(m.get('artifacts',{}))==set(GRAPH) and set(ref.get('sha256',{}))==set(GRAPH),'missing-artifact')
    for name,parents in GRAPH.items():
        entry=m['artifacts'][name]
        require(entry.get('file')==f'artifacts/{name}.json' and entry.get('parents')==parents,'manifest-edge')
        require(entry.get('sha256')==digest(data[name]),'byte-hash')
        require(ref['sha256'][name]==digest(data[name]),'reference-identity')
    d=docs(candidate)
    require(all(d[n].get('schema')=='ex132-v1' and d[n].get('config')=='f1' for n in GRAPH),'configuration')
    semantic(d)
    for name in GRAPH: require(valid_edges(candidate,name,d),'dependency-'+name)
    return 'fictitious graph consistent; no actual tool or board execution'

def replace(c,name,fn,repin=True):
    obj=json.loads(c['data'][name]); fn(obj); c['data'][name]=encode(obj)
    h=digest(c['data'][name]); c['manifest']['artifacts'][name]['sha256']=h
    if repin: c['reference']['sha256'][name]=h

def expect_bad(c,reason):
    try: verify(c)
    except Reject as e:
        require(str(e)==reason,f'wrong rejection: expected {reason}, got {e}')
        return
    raise Reject('accepted incorrect candidate: '+reason)

def negative_cases(base):
    n=0
    def test(c,reason):
        nonlocal n
        expect_bad(c,reason); n+=1
    c=copy.deepcopy(base); replace(c,'constraints',lambda x:x['clock'].update(period_ns=9.0))
    require(not valid_edges(c,'timing') and not valid_edges(c,'bitstream'),'constraint must invalidate both timing and bitstream parent bindings')
    test(c,'timing-constraint-propagation')
    c=copy.deepcopy(base); del c['data']['timing']; test(c,'missing-artifact')
    c=copy.deepcopy(base); replace(c,'hdl',lambda x:x.update(config='f2')); test(c,'configuration')
    c=copy.deepcopy(base); c['manifest']['artifacts']['hdl']['sha256']='0'*64; test(c,'byte-hash')
    c=copy.deepcopy(base); c['reference']['sha256']['hdl']='0'*64; test(c,'reference-identity')
    c=copy.deepcopy(base); c['manifest']['artifacts']['timing']['parents'].remove('constraints'); test(c,'manifest-edge')
    c=copy.deepcopy(base); replace(c,'source',lambda x:x.update(description='changed source')); test(c,'dependency-hdl')
    c=copy.deepcopy(base); replace(c,'params',lambda x:x.update(core_count=2)); replace(c,'hdl',lambda x:x['parents'].update(params=digest(c['data']['params']))); test(c,'hdl-parameter-propagation')
    c=copy.deepcopy(base); replace(c,'constraints',lambda x:x['clock'].update(period_ns=9.0)); replace(c,'timing',lambda x:x['parents'].update(constraints=digest(c['data']['constraints']))); test(c,'timing-constraint-propagation')
    c=copy.deepcopy(base); replace(c,'timing',lambda x:x.update(description='new timing bytes')); require(not valid_edges(c,'bitstream'),'old bitstream timing binding'); test(c,'dependency-bitstream')
    c=copy.deepcopy(base); replace(c,'timing',lambda x:x['ready_path'].update(logic_ns=4.7,slack_ns=-0.2)); test(c,'negative-slack')
    c=copy.deepcopy(base); replace(c,'timing',lambda x:x['hold_path'].update(logic_min_ns=0.1,slack_ns=-0.2)); test(c,'negative-slack')
    c=copy.deepcopy(base); replace(c,'constraints',lambda x:x['io']['sample_ready'].pop('min_ns')); test(c,'io-delay-coverage')
    c=copy.deepcopy(base); replace(c,'constraints',lambda x:x.update(clock={})); test(c,'clock')
    c=copy.deepcopy(base); replace(c,'constraints',lambda x:x['selected_objects'].remove('reg_capture')); test(c,'matched-objects')
    c=copy.deepcopy(base); replace(c,'constraints',lambda x:x.update(exceptions=['false-path all-to-all'])); test(c,'exception-policy')
    c=copy.deepcopy(base); replace(c,'synthesis',lambda x:x['resources']['LUT'].update(used=4097)); test(c,'resource-capacity')
    c=copy.deepcopy(base); replace(c,'board',lambda x:x.update(executed=True)); test(c,'board-plan')
    c=copy.deepcopy(base); replace(c,'asic',lambda x:x.update(released=True)); test(c,'asic-plan')
    c=copy.deepcopy(base); replace(c,'timing',lambda x:x['register_path'].update(slack_ns=42)); test(c,'slack-calculation')
    return n

if __name__=='__main__':
    try:
        candidate=load(); verify(candidate); count=negative_cases(candidate)
        print(f'PASS EX-132: {len(GRAPH)} real byte hashes, graph and synthetic arithmetic; {count} executed negative candidates; fictional plans only')
    except (Reject,OSError,ValueError,TypeError,KeyError) as error:
        print(f'FAIL EX-132: {error}',file=sys.stderr); sys.exit(1)
