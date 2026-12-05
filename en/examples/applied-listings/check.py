#!/usr/bin/env python3
"""Qualify the published reset, fixed-point, converter, netlist and trace examples."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

HERE=Path(__file__).resolve().parent
EXAMPLES=HERE.parent
sys.path.insert(0,str(EXAMPLES/'practical-listings'))
from tools import Tools,sha
from hdl import replay,synthesize

WORK=HERE/'.work'


def bits(value,width):return format(value % (1 << width),f'0{width}b')
def signed(value,width):return value-(1<<width) if value & (1<<(width-1)) else value
def sat(value,width):return max(-(1<<(width-1)),min((1<<(width-1))-1,value))
def step(time,**values):return dict(timeFs=str(time),values=values)


def native(dotnet,name,job):
    path=WORK/(name+'-job.json');path.write_text(json.dumps(job))
    p=subprocess.run([dotnet,str(HERE/'Runner/bin/Debug/net10.0/Runner.dll'),str(EXAMPLES),str(path)],
                     cwd=HERE,capture_output=True,text=True,timeout=120)
    if p.returncode:raise RuntimeError(name+': '+p.stderr[-2200:]+p.stdout[-500:])
    result=json.loads(p.stdout)
    (WORK/(name+'-native.json')).write_text(json.dumps(result,indent=2)+'\n')
    return result


def job(source,model,profile,seeds,events):
    return dict(mode='native',sources=[source,'csharp-hdl/Widths.cs'],model=model,
                profile=profile,seeds=seeds,events=events)


def compare(name,result,expected):
    if len(result['frames'])!=len(expected):raise AssertionError((name,'frame count',len(result['frames']),len(expected)))
    checks=0
    for frame,wanted in zip(result['frames'],expected,strict=True):
        for port,value in wanted.items():
            if frame['values'][port]!=value:raise AssertionError(('BOOK_NATIVE_MISMATCH',name,frame['timeFs'],port,frame['values'][port],value))
            checks+=1
    return checks


def reset_oracle(seeds,events):
    pins=seeds.copy();state=[0,0,0,0] if pins['ResetN']=='0' else [1,1,1,1]
    names=['FirstA','ResetAN','FirstB','ResetBN'];rows=[dict(zip(names,map(str,state)))]
    for event in events:
        old=pins.copy();previous=state.copy();pins.update(event['values'])
        if pins['ResetN']=='0':state=[0,0,0,0]
        else:
            if old['ClockA']=='0' and pins['ClockA']=='1':state[:2]=[1,previous[0]]
            if old['ClockB']=='0' and pins['ClockB']=='1':state[2:]=[1,previous[2]]
        rows.append(dict(zip(names,map(str,state))))
    return rows


def reset(dotnet,tools):
    seeds=dict(ClockA='0',ClockB='0',ResetN='0')
    events=[step(t*1000000,**v) for t,v in [(5,dict(ResetN='1')),(6,dict(ClockA='1')),(7,dict(ClockA='0')),
        (8,dict(ClockB='1')),(9,dict(ClockB='0')),(10,dict(ClockA='1')),(11,dict(ClockA='0')),
        (12,dict(ClockB='1')),(13,dict(ResetN='0'))]]
    rng=random.Random(96)
    events += [step((14+i)*1000000,ClockA=str(rng.randrange(2)),ClockB=str(rng.randrange(2)),ResetN=str(rng.randrange(4)!=0 and 1 or 0)) for i in range(80)]
    j=job('reset-release-domains/Hardware.cs','Book.ResetRelease.Hardware','async-register-reset-v1',seeds,events)
    directory=WORK/'reset';j['export']=str(directory)
    result=native(dotnet,'reset',j);checks=compare('reset',result,reset_oracle(seeds,events))
    routes=replay(tools,directory,result['frames'],'reset')
    cells=synthesize(tools,directory,'reset')
    controls=[]
    for name,before,after in [('wrong-polarity','ActiveLowReset = true','ActiveLowReset = false'),
                             ('stage-bypass','Hw.Next(A2, Hw.Q(A1));','Hw.Next(A2, Logic4.One);')]:
        mutant=dict(j);mutant.pop('export');mutant['replacements']={'reset-release-domains/Hardware.cs':{before:after}}
        changed=native(dotnet,'reset-'+name,mutant)
        try:compare(name,changed,reset_oracle(seeds,events))
        except AssertionError:controls.append(dict(name=name,compiled=True,detected=True))
        else:raise AssertionError('Undetected reset mutation')
    startup=job('reset-release-domains/Hardware.cs','Book.ResetRelease.Hardware','async-register-reset-v1',
        dict(ClockA='0',ClockB='0',ResetN='1'),[])
    observed=native(dotnet,'reset-inactive-startup',startup)
    checks+=compare('reset-inactive-startup',observed,[dict(FirstA='1',ResetAN='1',FirstB='1',ResetBN='1')])
    return dict(id='EX-096',identity=result['identity'],checks=checks,scenarios=len(events)+2,bookRows=7,routes=routes,
                synthesis=cells,controls=controls,capture=result,directory=str(directory))


def fixed(dotnet,tools):
    source='fixed-point-api/Hardware.cs';checks=0;routes=[];scenarios=0
    seeds=dict(Left='000',Right='000')
    events=[step(i+1,Left=bits(a,3),Right=bits(b,3)) for i,(a,b) in enumerate((a,b) for a in range(-4,4) for b in range(-4,4))]
    def tiny_rows():
        rows=[]
        for a,b in [(0,0)]+[(a,b) for a in range(-4,4) for b in range(-4,4)]:
            rows.append(dict(SumSat=bits(sat(a+b,3),3),SumWrap=bits(a+b,3),
                Even=bits(sat(round(Fraction(a*b,2)),3),3),Zero=bits(sat(int(Fraction(a*b,2)),3),3)))
        return rows
    j=job(source,'Book.FixedArithmetic.Tiny','fixed-point-v1',seeds,events);j['export']=str(WORK/'fixed-tiny')
    result=native(dotnet,'fixed-tiny',j);checks+=compare('fixed-tiny',result,tiny_rows());scenarios+=len(events)
    routes+=replay(tools,WORK/'fixed-tiny',result['frames'],'fixed-tiny');synthesize(tools,WORK/'fixed-tiny','fixed-tiny')
    mutant=dict(j);mutant.pop('export');mutant['replacements']={source:{'FixedPointRounding.NearestEven':'FixedPointRounding.TowardZero'}}
    changed=native(dotnet,'fixed-rounding-mutant',mutant)
    try:compare('fixed-rounding-mutant',changed,tiny_rows())
    except AssertionError:control=dict(name='halfway-rounding',compiled=True,detected=True)
    else:raise AssertionError('Rounding defect missed')
    values=[-128,-127,-65,-64,-13,-12,-4,-1,0,1,4,12,13,63,64,126,127]
    pairs=[(a,b) for a in values for b in values]
    for batch in range(0,len(pairs),64):
        seeds=dict(Clock='0',Reset='0',Enable='1',Stall='0',Left='00000000',Right='00000000')
        events=[];wanted=[dict(SumSat='00000000',Difference='00000000',Product='00000000',Integer='0000',Registered='00000000')];held=0
        for index,(a,b) in enumerate(pairs[batch:batch+64]):
            stall=int(index%7==3);enable=int(index%5!=2);reset=int(index%19==4)
            common=dict(SumSat=bits(sat(a+b,8),8),Difference=bits(a-b,8),Product=bits(sat(round(Fraction(a*b,8)),8),8),Integer=bits(sat(round(Fraction(a,8)),4),4))
            events.append(step(2*index+1,Clock='0',Reset=str(reset),Enable=str(enable),Stall=str(stall),Left=bits(a,8),Right=bits(b,8)))
            wanted.append(dict(common,Registered=bits(held,8)))
            held=0 if reset else sat(round(Fraction(a*b,8)),8) if enable and not stall else held
            events.append(step(2*index+2,Clock='1'));wanted.append(dict(common,Registered=bits(held,8)))
        name='fixed-wide-'+str(batch//64);directory=WORK/name
        j=job(source,'Book.FixedArithmetic.Hardware','fixed-point-v1',seeds,events);j['export']=str(directory)
        result=native(dotnet,name,j);checks+=compare(name,result,wanted);scenarios+=len(events)
        routes+=replay(tools,directory,result['frames'],name)
        if batch==0:synthesize(tools,directory,name)
    seeds=dict(Clock='0',Reset='0',Enable='0',Stall='0',Left='00000000',Right='00001000')
    j=job(source,'Book.FixedArithmetic.Hardware','fixed-point-v1',seeds,[step(1,Left='0000X000'),step(2,Left='0000Z000')]);j['export']=str(WORK/'fixed-unknown')
    unknown=native(dotnet,'fixed-unknown',j)
    for frame in unknown['frames'][1:]:
        for port in ['SumSat','Difference','Product','Integer']:
            assert set(frame['values'][port])=={'X'};checks+=1
    routes+=replay(tools,WORK/'fixed-unknown',unknown['frames'],'fixed-unknown')
    return dict(id='EX-140',identity=result['identity'],checks=checks,scenarios=scenarios+2,routes=routes,controls=[control])


def request(model,unit,values,seed=None):
    return dict(schema='chdl.ams.sampled-converter.request.v1',model=model,source='book-converter',input=dict(unit=unit),seed=seed,
        time=dict(epochFs='9007199254740999',periodFs='10000000',phaseFs='2500000'),samples=list(map(str,values)))


def converters(dotnet,tools):
    cases=[('adc','uniform-adc-8','uV',[-1,0,4095,4096,524287,524288,524289,1048575,1048576]),
           ('dac','uniform-dac-8','1',[-1,0,1,127,128,255,256])]
    records={};checks=0
    for name,model,unit,values in cases:
        payload=request(model,unit,values);result=native(dotnet,name,dict(mode='converter',request=payload));records[name]=result
        for i,row in enumerate(result['samples']):
            code=max(0,min(1048575,values[i]))//4096 if name=='adc' else max(0,min(255,values[i]))*4096
            assert row['value']==code
            t=9007199254740999+2500000+i*10000000
            assert int(row['sampleTimeFs'])==t and int(row['observedTimeFs'])==t+(1 if name=='adc' else 2)*10000000
            checks+=3
    payload=request('uniform-adc-8','mV',['524.287','524.288','524.289']);ramp=native(dotnet,'adc-ramp',dict(mode='converter',request=payload))
    assert [r['value'] for r in ramp['samples']]==[127,128,128];checks+=3
    a=native(dotnet,'adc-seed-a',dict(mode='converter',request=request('uniform-adc-8','uV',[524288]*16,'17')))
    b=native(dotnet,'adc-seed-b',dict(mode='converter',request=request('uniform-adc-8','uV',[524288]*16,'17')))
    c=native(dotnet,'adc-seed-c',dict(mode='converter',request=request('uniform-adc-8','uV',[524288]*16,'23')))
    assert a==b and a['originalStreamSha256']==c['originalStreamSha256'];assert a['samples']!=c['samples']
    state=17
    for row in a['samples']:
        state ^= (state<<13)&0xffffffff;state ^= state>>17;state ^= (state<<5)&0xffffffff
        noise=state%501-250;assert row['noiseUv']==noise and abs(noise)<=250;checks+=2
    return dict(id='EX-142',checks=checks,originalSamples=sum(len(r['samples']) for r in records.values())+3+48,
                sameSeedReplay=True,differentSeedPreservesOriginals=True,records=records,ramp=ramp,request=payload)


def adc_control(dotnet,tools,converter):
    rows=converter['ramp']['samples'];events=[step(1,Reset='0')]
    seeds=dict(Clock='0',Reset='1',Enable='1',Stall='0',Microvolts='0'*23)
    wanted=[dict(Code='00000000',Control='0'),dict(Code='00000000',Control='0')];previous=0
    for row in rows:
        events += [step(int(row['sampleTimeFs'])+5000000,Microvolts=bits(row['effectiveValue'],23)),step(int(row['observedTimeFs']),Clock='1'),step(int(row['observedTimeFs'])+1,Clock='0')]
        wanted += [dict(Code=bits(previous,8),Control=str(int(previous>=128))),dict(Code=bits(row['value'],8),Control=str(int(row['value']>=128))),dict(Code=bits(row['value'],8),Control=str(int(row['value']>=128)))];previous=row['value']
    j=job('converter-control/Hardware.cs','Book.SampledControl.Hardware','fixed-point-v1',seeds,events);j['export']=str(WORK/'adc-control')
    result=native(dotnet,'adc-control',j);checks=compare('adc-control',result,wanted)
    routes=replay(tools,WORK/'adc-control',result['frames'],'adc-control');synthesize(tools,WORK/'adc-control','adc-control')
    mutant=dict(j);mutant.pop('export');mutant['replacements']={'converter-control/Hardware.cs':{'Hw.U<W8>(128)':'Hw.U<W8>(64)'}}
    changed=native(dotnet,'adc-threshold-mutant',mutant)
    try:compare('adc-threshold-mutant',changed,wanted)
    except AssertionError:control=dict(name='wrong-threshold',compiled=True,detected=True)
    else:raise AssertionError('Threshold mutation missed')
    seeds2=dict(Clock='0',Reset='0',Enable='1',Stall='0',Microvolts=bits(524288,23))
    sequence=[dict(Clock='1'),dict(Clock='0',Stall='1',Microvolts=bits(0,23)),dict(Clock='1'),
        dict(Clock='0',Stall='0',Enable='0'),dict(Clock='1'),dict(Clock='0',Reset='1',Enable='1',Stall='1'),dict(Clock='1'),
        dict(Clock='0',Reset='0',Stall='0',Microvolts=bits(-1,23)),dict(Clock='1'),
        dict(Clock='0',Microvolts=bits(1048576,23)),dict(Clock='1')]
    events2=[step(i+1,**v) for i,v in enumerate(sequence)]
    pins=seeds2.copy();held=0;expected2=[dict(Code=bits(held,8),Control='0')]
    for event in events2:
        previous=pins.copy();pins.update(event['values'])
        if previous['Clock']=='0' and pins['Clock']=='1':
            if pins['Reset']=='1':held=0
            elif pins['Enable']=='1' and pins['Stall']=='0':held=max(0,min(255,signed(int(pins['Microvolts'],2),23)//4096))
        expected2.append(dict(Code=bits(held,8),Control=str(int(held>=128))))
    holdjob=job('converter-control/Hardware.cs','Book.SampledControl.Hardware','fixed-point-v1',seeds2,events2)
    holdjob['export']=str(WORK/'adc-hold')
    hold=native(dotnet,'adc-hold',holdjob);checks+=compare('adc-hold',hold,expected2)
    routes+=replay(tools,WORK/'adc-hold',hold['frames'],'adc-hold')
    return dict(id='EX-141',identity=result['identity'],checks=checks,scenarios=len(rows)+len(sequence),routes=routes,controls=[control],capture=result)


def inputs():
    files=list(HERE.glob('*.py'))+list((HERE/'Runner').glob('*'))+[EXAMPLES/'practical-listings/Runner/Design.cs',EXAMPLES/'practical-listings/tools.py',EXAMPLES/'csharp-hdl/Widths.cs',EXAMPLES/'Directory.Packages.props']
    for name in ['reset-release-domains','fixed-point-api','converter-control']:files+=list((EXAMPLES/name).glob('*.cs'))
    return {str(p.relative_to(EXAMPLES)):sha(p) for p in sorted(files) if p.is_file()}


def main():
    p=argparse.ArgumentParser();p.add_argument('--dotnet',default='dotnet');p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--section',action='append',choices=['reset','fixed','converters','adc','netlist','trace']);p.add_argument('--no-build',action='store_true');a=p.parse_args()
    WORK.mkdir(exist_ok=True)
    if not a.no_build:
        for args in [['restore','Runner/Runner.csproj'],['build','Runner/Runner.csproj','--no-restore','--disable-build-servers','-m:1']]:
            x=subprocess.run([a.dotnet,*args],cwd=HERE,capture_output=True,text=True)
            if x.returncode:raise RuntimeError(x.stdout+x.stderr)
    tools=Tools(a.tool_root,WORK)
    versions={name:tools.run('version-'+name,name,args).splitlines()[:3] for name,args in [('yosys',['-V']),('ghdl',['--version']),('iverilog',['-V'])]}
    tool_hashes={str(p.relative_to(a.tool_root)):sha(p) for name in ['yosys','ghdl','iverilog','vvp'] for p in [a.tool_root/'bin'/name,a.tool_root/'libexec'/name] if p.is_file()}
    before=inputs();results={};sections=a.section or ['reset','fixed','converters','adc','netlist','trace']
    for section in sections:
        if section=='reset':result=reset(a.dotnet,tools)
        elif section=='fixed':result=fixed(a.dotnet,tools)
        elif section=='converters':result=converters(a.dotnet,tools)
        elif section=='adc':
            if 'converters' not in results:results['converters']=converters(a.dotnet,tools)
            result=adc_control(a.dotnet,tools,results['converters'])
        elif section=='netlist':
            from netlist import qualify
            if 'reset' not in results:results['reset']=reset(a.dotnet,tools)
            stable=[]
            for event in json.loads((WORK/'reset-job.json').read_text())['events']:
                values=dict(event['values'])
                if 'ResetN' in values:
                    stable.append(step(int(event['timeFs'])-1,ResetN=values.pop('ResetN')))
                if values:stable.append(step(int(event['timeFs']),**values))
            target_seeds=dict(ClockA='0',ClockB='0',ResetN='0')
            target_job=job('reset-release-domains/BoardHardware.cs','Book.ResetRelease.Target.Hardware','async-register-reset-v1',target_seeds,stable)
            target_job['export']=str(WORK/'reset-target')
            target=native(a.dotnet,'reset-target',target_job)
            compare('reset-target',target,reset_oracle(target_seeds,stable))
            result=qualify(tools,results['reset'],dict(directory=str(WORK/'reset-target'),identity=target['identity'],capture=target))
        elif section=='trace':
            if 'converters' not in results:results['converters']=converters(a.dotnet,tools)
            if 'adc' not in results:results['adc']=adc_control(a.dotnet,tools,results['converters'])
            result=native(a.dotnet,'mixed-trace',dict(mode='trace',directory=str(WORK/'mixed-trace'),request=results['converters']['request'],capture=results['adc']['capture']))
            from trace_check import verify
            verify(result);result['id']='EX-144'
        results[section]=result
        (WORK/(section+'-results.json')).write_text(json.dumps(result,indent=2)+'\n');print(section.upper(),'PASS',flush=True)
    assert inputs()==before,'Verification inputs changed during run'
    for result in results.values():result.pop('directory',None);result.pop('capture',None)
    assets = json.loads((HERE/'Runner'/'obj/project.assets.json').read_text())
    runtime_package = next(name for name in assets["libraries"] if name.startswith("CSharpHDL.Runtime/"))
    report=dict(schema='book.current-examples-evidence.v1',sdk=runtime_package,versions=versions,toolExecutableHashes=tool_hashes,verificationInputs=before,results=results,receipts=tools.receipts,deviceActions=0)
    (WORK/'results.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
