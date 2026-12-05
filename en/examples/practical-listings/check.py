#!/usr/bin/env python3
"""Reproduce the current-SDK practice listings and their external-tool checks."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tools import Tools,sha
from replay import replay
from foreign_values import values
from configuration import bank

HERE=Path(__file__).resolve().parent
EXAMPLES=HERE.parent
WORK=HERE/'.work'

def stimuli():
    rows=[(1,0,0,0),(0,1,0,17),(0,1,0,33),(0,1,1,33),(0,0,1,0),(1,0,0,0),(0,1,0,42),(1,1,1,57)]
    rows += [(0,1,1,d) for d in range(256)] + [(0,0,1,0)]
    return [dict(Reset=r,InValid=v,OutReady=o,InData=d) for r,v,o,d in rows]


def native(dotnet,name,job,expected=0):
    path=WORK/(name+'-job.json');path.write_text(json.dumps(job))
    p=subprocess.run([dotnet,str(HERE/'Runner/bin/Debug/net10.0/Runner.dll'),str(EXAMPLES),str(path)],cwd=HERE,capture_output=True,text=True,timeout=180)
    if p.returncode!=expected:raise RuntimeError(name+' native exit '+str(p.returncode)+' '+p.stdout[-500:]+' '+p.stderr[-2500:])
    result=json.loads(p.stdout)
    if expected and (not result.get('compiled') or result.get('status')!='mismatch'):raise RuntimeError('Control failed before native comparison')
    (WORK/(name+'-native.json')).write_text(json.dumps(result,indent=2)+'\n')
    return result


def job(source,model):return dict(sources=[source,'csharp-hdl/Widths.cs'],model=model)


def fixed(dotnet,tools):
    config=job('fixed-point/Hardware.cs','Book.FixedPoint.Hardware');cases=[]
    for adc in range(1024):
        # Fraction/round is independent of the hardware restoring divider.
        raw=round(Fraction(66*adc,1023)*16-160)
        rem=abs(1056*adc-163680)%1023
        cases.append(dict(inputs={'ADC':adc},expect={'Raw':raw%65536,'Remainder':rem}))
    config.update(cases=cases,export=str(WORK/'fixed'))
    result=native(dotnet,'fixed',config)
    frames=[trace[0] for trace in result['result']['traces']]
    routes=replay(tools,WORK/'fixed',frames)
    # A compiled source defect must reach and fail the independent value check.
    bad=dict(config);bad.pop('export');bad['replacements']={'fixed-point/Hardware.cs':{'Hw.ShiftLeft(a, 5)':'Hw.ShiftLeft(a, 4)'}}
    control=native(dotnet,'fixed-control',bad,2)
    synthesis(tools,WORK/'fixed')
    return dict(identity=result['identity'],checks=result['result']['checks'],scenarios=1024,routes=routes,control=control)


def host(dotnet,tools):
    config=job('measurement-station/Hardware.cs','Book.LP01.Hardware');config.update(stimuli=stimuli(),export=str(WORK/'lp01'))
    result=native(dotnet,'host',config)
    if not result['result']['coverage']['complete']:raise RuntimeError('Regression has unactivated bins')
    routes=replay(tools,WORK/'lp01',result['result']['trace'])
    controls=[]
    for name,old,new in [('wrong-mask','Hw.U<W8>(255)','Hw.U<W8>(254)'),('overwrite-stall','Hw.Read(InValid) & Hw.Read(InReady)','Hw.Read(InValid)')]:
        bad=dict(config);bad.pop('export');bad['replacements']={'measurement-station/Hardware.cs':{old:new}}
        controls.append(native(dotnet,name,bad,2))
    idle=dict(config);idle.pop('export');idle['stimuli']=[dict(Reset=0,InValid=0,OutReady=1,InData=0)]*8
    inactive=native(dotnet,'idle-only',idle)
    if inactive['result']['coverage']['complete']:raise RuntimeError('Vacuous input accepted')
    synthesis(tools,WORK/'lp01')
    return dict(identity=result['identity'],checks=result['result']['checks'],scenarios=len(config['stimuli']),coverage=result['result']['coverage'],routes=routes,controls=controls,idleComparisonPassed=True,idleCoverageAccepted=False)


def foreign(dotnet,tools):
    manifest=json.loads((EXAMPLES/'external-ip-binding/binding.json').read_text())
    for source in manifest['sourceOrder']:
        if sha(EXAMPLES/source['path'])!=source['sha256']:raise RuntimeError('Foreign source identity changed')
    tables=values(tools,EXAMPLES);rows=stimuli();pending=[];data=0;steps=[]
    for i,row in enumerate(rows):
        low=dict(Clock=0,**row,ForeignY=tables['verilog'][row['InData']]);steps.append(dict(time=2*i+1,set=low))
        take=row['InValid'] and (not pending or row['OutReady']);pop=bool(pending) and row['OutReady']
        if row['Reset']:pending=[]
        else:
            if pop:pending.pop(0)
            if take:data=tables['verilog'][row['InData']];pending.append(data)
        expected=dict(OutValid=int(bool(pending)),InReady=int(not pending or row['OutReady']),OutData=data,ForeignX=row['InData'])
        steps.append(dict(time=2*i+2,set={'Clock':1},expect=expected))
    config=job('external-ip/Hardware.cs','Book.Foreign.Hardware');config.update(cases=[dict(inputs={},steps=steps)],export=str(WORK/'foreign'))
    result=native(dotnet,'foreign',config);frames=result['result']['traces'][0]
    routes=replay(tools,WORK/'foreign',frames,foreign=True,verilog_extra=[str(EXAMPLES/'external-ip/xor8.v')],vhdl_extra=[str(EXAMPLES/'external-ip/xor8.vhd')])
    routes+=replay(tools,WORK/'foreign',frames,foreign=True,verilog_extra=[str(EXAMPLES/'external-ip/xor8.v')],vhdl_libraries=['teach_lib'])
    # Wrong library/generic cannot pass elaboration as a successful binding.
    h=tools.work/'wrong-library.vhd';h.write_text('library ieee;use ieee.std_logic_1164.all;entity wrong_library is end;architecture a of wrong_library is signal x,y:std_ulogic_vector(7 downto 0);begin ip:entity work.xor_generic generic map(WIDTH=>8)port map(x,y);end;')
    rejection=tools.run('foreign-wrong-library','ghdl',['-a','--std=08',str(h)],expected=1)
    if 'not found' not in rejection:raise RuntimeError('Wrong library rejected at unexpected gate')
    bad=tools.work/'wrong-port.v'
    bad.write_text('module wrong_port;reg [7:0] x;wire [7:0] y;xor8_verilog ip({x[0],x[1],x[2],x[3],x[4],x[5],x[6],x[7]},y);initial begin x=1;#1;if(y!==8\'hfe)$fatal(1,"port mapping mismatch");$finish;end endmodule')
    tools.run('foreign-wrong-port-compile','iverilog',['-g2001','-s','wrong_port','-o','wrong-port.vvp',str(EXAMPLES/'external-ip/xor8.v'),str(bad)])
    wrong=tools.run('foreign-wrong-port-detect','vvp',['wrong-port.vvp'],expected=1)
    if 'port mapping mismatch' not in wrong:raise RuntimeError('Wrong mapping failed before behavioral comparison')
    return dict(identity=result['identity'],checks=result['result']['checks'],scenarios=len(rows),bindingManifestSha256=sha(EXAMPLES/'external-ip-binding/binding.json'),wrongPortCompiled=True,wrongPortDetected=True,originalInputsPerLanguage=256,routes=routes,wrongLibraryRejected=True,profile='book-owned acyclic binary boundary; actual original HDL execution; no general SDK foreign-import claim')


def generate(dotnet,tools):
    sys.path.append(str(EXAMPLES/'csharp-hdl'));from oracles import suite
    configurations=[]
    for index,scenario in enumerate(suite('EX-109')):
        n,mode=bank(index//2,index%2)
        # Convert old independent bit-string cases to numeric host inputs.
        numeric=lambda values:{k:int(v,2) for k,v in values.items()}
        case=dict(inputs=numeric(scenario['inputs']),steps=[dict(time=s['time'],set=numeric(s['set']),**({'expect':numeric(s['expect'])} if 'expect'in s else {})) for s in scenario['steps']])
        config=job('generate-channel-bank/Hardware.cs','Book.EX109.Hardware');config.update(replacements={'generate-channel-bank/Hardware.cs':scenario['replace']},cases=[case],export=str(WORK/f'bank-{n}-{mode}'))
        result=native(dotnet,f'bank-{n}-{mode}',config)
        if result['identity']['instances']!=n+2 or result['identity']['registers']!=n:raise RuntimeError('Elaborated bank cardinality mismatch')
        frames=result['result']['traces'][0]
        routes=replay(tools,WORK/f'bank-{n}-{mode}',frames)
        for choice in ['if','case']:
            original={lang:dict(top='bank_'+choice,files=[str(HERE/'hdl'/('lanes.'+ext)),str(HERE/'hdl'/('bank_'+choice+'.'+ext))]) for lang,ext in [('verilog','v'),('vhdl','vhd')]}
            original['verilog']['generic']=f' #(.N({n}),.MODE({mode}))'
            original['vhdl']['generic']=f' generic map(N=>{n},MODE=>{mode})'
            routes+=replay(tools,WORK/f'bank-{n}-{mode}',frames,original=original)
        configurations.append(dict(N=n,MODE=mode,identity=result['identity'],checks=result['result']['checks'],routes=routes))
        print('GENERATE',n,mode,'PASS',flush=True)
    # Compile the actual printed editable target, not a renamed report entry.
    scenario=suite('EX-109')[4]
    case=dict(inputs=numeric(scenario['inputs']),steps=[dict(time=x['time'],set=numeric(x['set']),**({'expect':numeric(x['expect'])} if 'expect'in x else {})) for x in scenario['steps']])
    target=job('practical-listings/Target.cs','Book.MigrationCopy.Hardware');target.update(cases=[case],export=str(WORK/'migration-target'))
    target_result=native(dotnet,'migration-target',target)
    target_routes=replay(tools,WORK/'migration-target',target_result['result']['traces'][0])
    rejected=[]
    for count,mode in [(-1,0),(5,0),(2,2),(2,'runtime'),(True,0)]:
        try:bank(count,mode)
        except ValueError:rejected.append([count,mode])
        else:raise RuntimeError('Invalid configuration accepted')
    return dict(target=dict(identity=target_result['identity'],checks=target_result['result']['checks'],routes=target_routes),invalidConfigurationsRejected=rejected,configurations=configurations,checks=sum(x['checks'] for x in configurations)+target_result['result']['checks'],scenarios=len(configurations),automaticImport=False,sourceOrigin='manual correspondence; current-source identity verified; no importer provenance asserted')


def synthesis(tools,directory):
    meta=json.loads((directory/'export.json').read_text());files=[str(directory/'verilog'/f['path']) for f in meta['verilog']['files']]
    script='read_verilog -DSYNTHESIS '+' '.join(files)+'; synth -top '+meta['verilog']['top']+'; check -assert; scc -expect 0; stat; write_json '+str(directory/'synth.json')
    tools.run(directory.name+'-synthesis','yosys',['-Q','-T','-p',script])


def input_hashes():
    paths=[p for p in HERE.rglob('*') if p.is_file() and not any(x in p.relative_to(HERE).parts for x in ['.work','bin','obj','__pycache__'])]
    paths += [EXAMPLES/p for p in ['fixed-point/Hardware.cs','external-ip/Hardware.cs','external-ip/xor8.v','external-ip/xor8.vhd','external-ip-binding/xor_types.vhd','external-ip-binding/xor_generic.vhd','generate-channel-bank/Hardware.cs','measurement-station/Hardware.cs','csharp-hdl/Widths.cs','csharp-hdl/oracles.py','external-ip-binding/binding.json']]
    return {p.relative_to(EXAMPLES).as_posix():sha(p) for p in sorted(set(paths))}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dotnet',default='dotnet');p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--section',action='append',choices=['fixed','host','foreign','generate','formal','automation']);p.add_argument('--no-build',action='store_true');a=p.parse_args()
    WORK.mkdir(exist_ok=True)
    if not a.no_build:
        for args in [['restore','Runner/Runner.csproj'],['build','Runner/Runner.csproj','--no-restore']]:subprocess.run([a.dotnet,*args],cwd=HERE,check=True,capture_output=True,text=True)
    tools=Tools(a.tool_root,WORK);before=input_hashes();results={}
    for section in a.section or ['fixed','host','foreign','generate','formal','automation']:
        if section=='formal':from formal import qualify;result=qualify(a.dotnet,tools)
        elif section=='automation':from automation import qualify;result=qualify(a.dotnet,tools)
        else:result=globals()[section](a.dotnet,tools)
        results[section]=result
        (WORK/(section+'-results.json')).write_text(json.dumps(result,indent=2)+'\n');print(section.upper(),'PASS',flush=True)
    if before!=input_hashes():raise RuntimeError('Verification inputs changed during run')
    versions={name:tools.run('version-'+name,name,args).splitlines()[:3] for name,args in [('yosys',['-V']),('ghdl',['--version']),('iverilog',['-V']),('z3',['--version'])]}
    toolHashes={str(path.relative_to(tools.root)):sha(path) for name in ['yosys','iverilog','vvp','ghdl','yosys-smtbmc','z3'] for path in [tools.root/'bin'/name,tools.root/'libexec'/name] if path.is_file()}
    assets = json.loads((HERE/'Runner'/'obj/project.assets.json').read_text())
    runtime_package = next(name for name in assets["libraries"] if name.startswith("CSharpHDL.Runtime/"))
    report=dict(schema='book.practice-evidence.v1',toolExecutableHashes=toolHashes,sdk=runtime_package,verificationInputs=before,results=results,receipts=tools.receipts,versions=versions,deviceActions=0)
    (WORK/'results.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
