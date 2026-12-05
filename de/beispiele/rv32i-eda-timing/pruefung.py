#!/usr/bin/env python3
"""EX-133: bounded synthetic timing/coverage arithmetic, not an STA tool."""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json


def number(value):
    if not isinstance(value, str):
        raise ValueError('numbers must be decimal strings')
    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('invalid decimal') from exc
    if not result.is_finite() or result < 0 or result > 1000:
        raise ValueError('out-of-range or non-finite time')
    return result


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def profile():
    # The names are fictional logical objects, not a claim about any FPGA pins.
    target = {'id':'f1', 'clock_ports':['clk'], 'inputs':['data_in','ready_in'], 'outputs':['data_out','ready_out'],
              'starts':['cpu.q','ready_in','ext_async'], 'ends':['mmio.d','ready_out','sync1.d']}
    constraints = {
        'clocks':{'core_clk':{'source':'clk','period':'10.0','uncertainty':'1.0'}},
        'relations':[{'from':'core_clk','to':'core_clk','kind':'same-clock'}],
        'inputs':{'data_in':{'min':'1.0','max':'2.0'},'ready_in':{'min':'1.0','max':'2.0'}},
        'outputs':{'data_out':{'min':'0.5','max':'2.5'},'ready_out':{'min':'0.5','max':'2.5'}},
        'paths':{'register':{'from':'cpu.q','to':'mmio.d'},'ready':{'from':'ready_in','to':'ready_out'}},
        'exceptions':[]}
    return target, constraints


def measured_report(target, constraints, *, ready_comb='4.2', reg_setup='0.5', hold='0.3'):
    """Create a fictional report in the named configuration, no tool executes."""
    period = number(constraints['clocks']['core_clk']['period'])
    uncertainty = number(constraints['clocks']['core_clk']['uncertainty'])
    ins = constraints['inputs']['ready_in']; outs = constraints['outputs']['ready_out']
    reg_slack = period-(Decimal('0.6')+Decimal('4.2')+number(reg_setup)+uncertainty)
    ready_slack = period-(number(ins['max'])+number(ready_comb)+number(outs['max'])+uncertainty)
    # Explicit classroom convention, not a physical STA formula: separate hold.
    hold_slack = Decimal('0.2')+Decimal('0.4')-number(hold)
    return {'target_hash':fingerprint(target), 'constraints_hash':fingerprint(constraints),
            'register_setup_slack':str(reg_slack),'ready_setup_slack':str(ready_slack),
            'register_hold_slack':str(hold_slack),
            'resources':{'lut':[640,4096], 'ff':[380,8192], 'ram':[2,12], 'dsp':[0,8]}}


def slack(value):
    if not isinstance(value, str):
        raise ValueError('slack must be a decimal string')
    try:
        v = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('invalid slack') from exc
    if not v.is_finite() or abs(v) > 1000:
        raise ValueError('invalid slack')
    return v


def validate_and_decide(target, constraints, report):
    """Return all independent findings; never infer completeness from slack."""
    if not isinstance(target,dict) or not isinstance(constraints,dict) or not isinstance(report,dict):
        raise ValueError('objects required')
    if target != profile()[0]:
        raise ValueError('unsupported fictional target/profile')
    if set(constraints) != {'clocks','relations','inputs','outputs','paths','exceptions'}:
        raise ValueError('invalid constraint schema')
    if set(report) != {'target_hash','constraints_hash','register_setup_slack','ready_setup_slack','register_hold_slack','resources'}:
        raise ValueError('invalid report schema')
    findings = []
    clocks=constraints['clocks']
    if not isinstance(clocks,dict): raise ValueError('invalid clocks')
    if set(clocks) != {'core_clk'}:
        findings.append('clock-missing-or-unexpected')
    else:
        clock=clocks['core_clk']
        if set(clock) != {'source','period','uncertainty'}: raise ValueError('invalid clock fields')
        if clock['source'] not in target['clock_ports']:
            findings.append('clock-source-unmatched')
        if number(clock['period']) == 0: raise ValueError('zero clock period')
        number(clock['uncertainty'])
    if not isinstance(constraints['relations'],list): raise ValueError('invalid relations')
    if constraints['relations'] != [{'from':'core_clk','to':'core_clk','kind':'same-clock'}]:
        findings.append('clock-relation-missing-or-invalid')
    for group,required in (('inputs',target['inputs']),('outputs',target['outputs'])):
        ports=constraints[group]
        if not isinstance(ports,dict): raise ValueError('invalid port constraints')
        if set(ports)-set(required): findings.append(group+'-unknown-port')
        for port in required:
            io=ports.get(port)
            if not isinstance(io,dict):
                findings.append(group+'-'+port+'-missing')
                continue
            if set(io)-{'min','max'}: raise ValueError('invalid I/O fields')
            for bound in ('min','max'):
                if bound not in io:
                    findings.append(group+'-'+port+'-'+bound+'-missing')
                else:
                    number(io[bound])
            if 'min' in io and 'max' in io and number(io['min'])>number(io['max']):
                findings.append(group+'-'+port+'-min-greater-than-max')
    paths=constraints['paths']
    if not isinstance(paths,dict) or set(paths) != {'register','ready'}: raise ValueError('invalid paths')
    for kind in ('register','ready'):
        path=paths[kind]
        if not isinstance(path,dict) or set(path) != {'from','to'}: raise ValueError('invalid path fields')
        if path['from'] not in target['starts'] or path['to'] not in target['ends']:
            findings.append(kind+'-unmatched-endpoint')
        if path != profile()[1]['paths'][kind]:
            findings.append(kind+'-wrong-selected-path')
    # Only a pinned illustrative asynchronous path is authorized for this toy
    # policy. A real design needs reviewed CDC and exact target-side endpoint proof.
    exceptions=constraints['exceptions']
    if not isinstance(exceptions,list): raise ValueError('invalid exceptions')
    allowed={'from':'ext_async','to':'sync1.d','evidence':'CDC-01','qualified':True}
    for exc in exceptions:
        if not isinstance(exc,dict) or exc != allowed or type(exc.get('qualified')) is not bool:
            findings.append('exception-unqualified-or-overbroad')
    if len(exceptions)>1: findings.append('duplicate-exception')
    if report['target_hash'] != fingerprint(target): findings.append('target-evidence-stale')
    if report['constraints_hash'] != fingerprint(constraints): findings.append('constraints-evidence-stale')
    for name in ('register_setup_slack','ready_setup_slack','register_hold_slack'):
        if slack(report[name]) < 0: findings.append(name+'-negative')
    resources=report['resources']
    if not isinstance(resources,dict) or set(resources) != {'lut','ff','ram','dsp'}: raise ValueError('invalid resources')
    percentages={}
    for key,pair in resources.items():
        if not isinstance(pair,list) or len(pair)!=2 or any(type(x) is not int for x in pair): raise ValueError('invalid resource values')
        used, available=pair
        if available<=0 or used<0 or used>available: raise ValueError('resource use out of bounds')
        percentages[key] = Decimal(100)*Decimal(used)/Decimal(available)
    return {'healthy':not findings,'findings':findings,'percentages':percentages}


def require(condition, message):
    if not condition: raise RuntimeError(message)


def tests():
    target,c = profile(); report=measured_report(target,c)
    require(report['register_setup_slack']=='3.7' and report['ready_setup_slack']=='0.3', 'fixed setup arithmetic')
    require(report['register_hold_slack']=='0.3','fixed independent hold arithmetic')
    result=validate_and_decide(target,c,report)
    require(result['healthy'] and not result['findings'],'complete baseline')
    require(result['percentages']['lut']==Decimal('15.625') and result['percentages']['ff']==Decimal('4.638671875'), 'fixed LUT/FF percentages')
    require(result['percentages']['ram'].quantize(Decimal('0.0001'))==Decimal('16.6667') and result['percentages']['dsp']==0, 'fixed RAM/DSP percentages')
    print('baseline: register setup +3.7 ns, ready setup +0.3 ns, register hold +0.3 ns; healthy')
    def bad_case(name, mutate_constraints=None, mutate_report=None, required=()):
        altered=deepcopy(c); observed=deepcopy(report)
        if mutate_constraints: mutate_constraints(altered)
        if mutate_report: mutate_report(observed)
        actual=validate_and_decide(target,altered,observed)
        require(not actual['healthy'] and all(x in actual['findings'] for x in required),name+': wrong findings '+repr(actual))
        print(name+': '+', '.join(actual['findings']))
    bad_case('missing-clock-positive-slack',lambda x:x['clocks'].clear(), required=('clock-missing-or-unexpected','constraints-evidence-stale'))
    bad_case('unmatched-clock-source',lambda x:x['clocks']['core_clk'].update({'source':'missing_clk'}), required=('clock-source-unmatched','constraints-evidence-stale'))
    bad_case('missing-relation',lambda x:x['relations'].clear(), required=('clock-relation-missing-or-invalid','constraints-evidence-stale'))
    bad_case('missing-output-min-positive-slack',lambda x:x['outputs']['ready_out'].pop('min'), required=('outputs-ready_out-min-missing','constraints-evidence-stale'))
    bad_case('unknown-endpoint',lambda x:x['paths']['register'].update({'to':'no-such-register.d'}), required=('register-unmatched-endpoint','constraints-evidence-stale'))
    bad_case('wrong-real-endpoint',lambda x:x['paths']['register'].update({'to':'sync1.d'}), required=('register-wrong-selected-path','constraints-evidence-stale'))
    bad_case('broad-false-path',lambda x:x['exceptions'].append({'from':'*','to':'*','evidence':'CDC-01','qualified':True}), required=('exception-unqualified-or-overbroad','constraints-evidence-stale'))
    bad_case('unqualified-false-path',lambda x:x['exceptions'].append({'from':'ext_async','to':'sync1.d','evidence':'','qualified':False}), required=('exception-unqualified-or-overbroad','constraints-evidence-stale'))
    bad_case('negative-hold',mutate_report=lambda x:x.update(register_hold_slack='-0.1'), required=('register_hold_slack-negative',))
    bad_case('negative-register-setup',mutate_report=lambda x:x.update(register_setup_slack='-0.1'), required=('register_setup_slack-negative',))
    degraded=measured_report(target,c,ready_comb='4.7')
    require(degraded['ready_setup_slack']=='-0.2','fixed degraded ready calculation')
    bad_case('negative-ready-setup',mutate_report=lambda x:x.update(degraded), required=('ready_setup_slack-negative',))
    bad_case('stale-after-constraint-change',lambda x:x['clocks']['core_clk'].update({'period':'11.0'}), required=('constraints-evidence-stale',))
    qualified=deepcopy(c); qualified['exceptions'].append({'from':'ext_async','to':'sync1.d','evidence':'CDC-01','qualified':True})
    require(validate_and_decide(target,qualified,measured_report(target,qualified))['healthy'],'bounded illustrative exception')
    # Every malformed value must be rejected, including when Python is optimized.
    for item in ('NaN','Infinity','-1','1001',3.0,True):
        try: number(item)
        except ValueError: continue
        raise RuntimeError('invalid time accepted: '+repr(item))
    try: slack('NaN')
    except ValueError: pass
    else: raise RuntimeError('NaN slack accepted')
    print('PASS: 12 negative cases, qualified toy exception, seven input rejections')


if __name__=='__main__': tests()
