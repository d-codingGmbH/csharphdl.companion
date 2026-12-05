#!/usr/bin/env python3
"""Source-bound leaf export, full-system synthesis and finite EDA qualification."""
from datetime import date
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from compose import compose
from benches import benches
from replay import record

HERE=Path(__file__).resolve().parent
WORK=HERE/'.work'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def inputs():
    paths=list(HERE.glob('*.py'))+[HERE/'components.json',HERE.parent/'Directory.Packages.props',HERE/'global.json']
    for folder in ['Runner','Native']:paths+=list((HERE/folder).glob('*.cs'))+list((HERE/folder).glob('*.csproj'))+list((HERE/folder).glob('*.json'))
    paths+=list((HERE.parent/'rv32i-core').glob('*.py'))+[HERE.parent/'rv32i-core/Runner/Program.cs',HERE.parent/'rv32i-core/ports.json',HERE.parent/'rv32i-core/sources.json',HERE.parent/'rv32i-isa-reference/isa_reference.py',HERE.parent/'lp02-program-trace/program.json',HERE.parent/'lp02-program-oracle/expectations.json']
    paths+=[HERE.parent/name for name in json.loads((HERE.parent/'rv32i-core/sources.json').read_text())]
    return {p.relative_to(HERE.parent).as_posix():sha(p) for p in paths}


def tool_inputs(root):
    paths=[]
    for name in ['yosys','yosys-abc','iverilog','vvp','ghdl','nextpnr-ecp5','realpath']:
        paths += [root/'bin'/name,root/'libexec'/name]
    for folder in ['share/yosys','lib/ivl','lib/ghdl']:
        paths += [p for p in (root/folder).rglob('*') if p.is_file()]
    paths += [p for p in root.rglob('*45k*') if p.is_file()]
    hashes={p.relative_to(root).as_posix():sha(p) for p in paths if p.is_file()}
    return dict(files=len(hashes),sha256=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),
        selectedExecutables={k:v for k,v in hashes.items() if k.startswith(('bin/','libexec/'))})


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--dotnet',default='dotnet');parser.add_argument('--tool-root',type=Path,required=True)
    args=parser.parse_args();root=args.tool_root.resolve();WORK.mkdir(exist_ok=True)
    for project in ['Runner','Native']:
        subprocess.run([args.dotnet,'restore',f'{project}/{project}.csproj'],cwd=HERE,check=True,capture_output=True,text=True)
        subprocess.run([args.dotnet,'build',f'{project}/{project}.csproj','--no-restore'],cwd=HERE,check=True,capture_output=True,text=True)
    before=inputs();tools=tool_inputs(root);receipts=[];warnings={}
    (WORK/'initial-inputs.json').write_text(json.dumps({'verificationInputs':before,'tools':tools},indent=2)+'\n')
    def clean(text):
        return text.replace(str(root),'<TOOL_ROOT>').replace(str(HERE.parent),'<EXAMPLES>').replace(str(HERE),'<EDA>').replace(str(Path(args.dotnet).resolve()),'<DOTNET>')
    def run(name,tool,arguments,expected=0,timeout=300):
        executable=str(root/'bin'/tool) if tool!='dotnet' else args.dotnet
        start=time.monotonic();p=subprocess.run([executable,*arguments],cwd=WORK,capture_output=True,text=True,timeout=timeout)
        output=clean(p.stdout+p.stderr);log=WORK/(name+'.log');log.write_text(output)
        receipts.append(dict(stage=name,tool=tool,arguments=[clean(str(x)) for x in arguments],exitCode=p.returncode,seconds=round(time.monotonic()-start,3),log=log.name,logSha256=sha(log)))
        (WORK/'stage-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
        if p.returncode!=expected:raise RuntimeError(name+' exit='+str(p.returncode)+'\n'+output[-4000:])
        return output
    components=json.loads((HERE/'components.json').read_text());exports={}
    for name,selection in {'full':None,**components}.items():
        target=WORK/name;target.mkdir(exist_ok=True);a=[str(HERE/'Runner/bin/Debug/net10.0/Runner.dll'),str(HERE.parent),str(target)]
        if selection:
            p=target/'selection.json';p.write_text(json.dumps(selection));a.append(str(p))
        run('export-'+name,'dotnet',a)
        exports[name]=json.loads((target/'export-results.json').read_text());print('EXPORT',name,exports[name]['verilog']['status'],exports[name]['vhdl']['status'],flush=True)
    for lang, expected in {'verilog': 'OutputExpansion', 'vhdl': 'ResourceLimit'}.items():
        finding = exports['full'][lang].get('code')
        if finding != expected:
            raise RuntimeError(f'Full {lang} export returned {finding}, expected {expected}')
    composition=compose(WORK,components);shape=benches(HERE)
    native=record(args.dotnet)
    vfiles=composition['files']['verilog'];read='read_verilog -DSYNTHESIS '+' '.join(vfiles)+'; '
    run('structural','yosys',['-Q','-T','-p',read+'hierarchy -check -top book_rv32i; flatten; proc; opt; check -assert; scc -expect 0; stat; write_json composed/structural.json'])
    run('generic-synthesis','yosys',['-Q','-T','-p',read+'synth -top book_rv32i -flatten; check -assert; scc -expect 0; stat; write_json composed/generic.json; write_verilog -noattr composed/generic.v'])
    run('ecp5-synthesis','yosys',['-Q','-T','-p',read+'synth_ecp5 -top book_rv32i -noiopad -nobram -nolutram -json composed/ecp5.json; check -assert; scc -expect 0; stat; write_verilog -noattr composed/ecp5.v'])
    ecp5=json.loads((WORK/'composed/ecp5.json').read_text())['modules']['book_rv32i'];counts=Counter(c['type'] for c in ecp5['cells'].values())
    allowed={'LUT4','TRELLIS_FF','CCU2C','PFUMX','L6MUX21','$scopeinfo'}
    if set(counts)-allowed:raise RuntimeError('Unexpected mapped primitive: '+str(set(counts)-allowed))
    clock=ecp5['ports']['Clock']['bits'];flops=[c for c in ecp5['cells'].values() if c['type']=='TRELLIS_FF']
    for cell in flops:
        if cell['connections']['CLK']!=clock or cell['parameters'].get('CLKMUX','CLK')!='CLK':raise RuntimeError('Mapped register lost the root positive clock')
        if cell['parameters'].get('SRMODE','LSR_OVER_CE')=='ASYNC':raise RuntimeError('Unexpected asynchronous mapped control')
        if cell['parameters'].get('LSRMODE','LSR')=='PRLD':raise RuntimeError('Floating preload M would be significant')
    for p in ecp5['ports'].values():
        if any(bit in ['x','z'] for bit in p['bits']):raise RuntimeError('Unknown mapped root endpoint')
    primitive=WORK/'primitives';primitive.mkdir(exist_ok=True);primitive_hashes={}
    for name in ['cells_sim_ecp5.v','common_sim.vh','ccu2c_sim.vh','cells_ff.vh','cells_io.vh']:
        shutil.copy2(root/'share/yosys/lattice'/name,primitive/name);primitive_hashes[name]=sha(primitive/name)
    for mode in ['logical','synthesis','generic','ecp5']:
        a=['-g2001','-gno-xtypes','-gstrict-expr-width','-Wall']
        if mode=='synthesis':a+=['-DSYNTHESIS']
        if mode=='ecp5':a+=['-Iprimitives']
        a+=['-s','book_bench','-o','composed/'+mode+'.vvp']
        a+=vfiles if mode in ['logical','synthesis'] else ['composed/'+mode+'.v']
        a+=['composed/bench.v']
        if mode=='ecp5':a+=['primitives/cells_sim_ecp5.v']
        text=run('compile-'+mode,'iverilog',a);warnings[mode]=dict(count=text.lower().count('warning:'),floatingUnusedM=text.count('(M) floating'))
    for file in composition['files']['vhdl']+['composed/bench.vhd']:run('vhdl-analyze-'+Path(file).stem,'ghdl',['-a','--std=08',file])
    run('vhdl-elaborate','ghdl',['-e','--std=08','book_bench'])
    replay=[]
    for mode in ['logical','synthesis','generic','ecp5','vhdl-logical','vhdl-synthesis']:
        for row in native['results']:
            vector='vectors/'+row['vectorFile']
            if sha(WORK/vector)!=row['vectorSha256']:raise RuntimeError('Changed replay input')
            if mode.startswith('vhdl-'):
                text=run('replay-'+mode+'-'+row['name'],'ghdl',['-r','--std=08','book_bench','-gVectorFile='+vector,'-gSynthesisMode='+('true' if mode.endswith('synthesis') else 'false'),'--assert-level=error'],timeout=60)
            else:text=run('replay-'+mode+'-'+row['name'],'vvp',['composed/'+mode+'.vvp','+VECTORS='+vector],timeout=60)
            match=re.search(r'PASS REPLAY\s+(\d+)',text)
            if not match or int(match[1])!=row['vectorRows']:raise RuntimeError('Incomplete replay')
        replay.append(dict(mode=mode,programs=len(native['results']),frames=sum(r['vectorRows'] for r in native['results']),outputBitsPerFrame=shape['outputWidth']))
        print('REPLAY PASS',mode,len(native['results']),'programs',flush=True)
    # A real structural wiring fault must compile and fail at the native comparison.
    bus=next(b for b in composition['bindings'] if b['component']=='bus');net=bus['ports']['Mask'];port=json.loads((WORK/'bus/verilog/ports.json').read_text())['Mask']['name']
    text=(WORK/'composed/system.v').read_text();old='.'+port+'('+net+')';new='.'+port+'(bad_mask)'
    if text.count(old)!=1:raise RuntimeError('Mutation target not unique')
    text=text.replace(old,new).replace('module book_rv32i(','module book_rv32i(')
    text=text.replace('assign ','wire [3:0] bad_mask;\nassign bad_mask = {'+','.join(net+'['+str(i)+']' for i in range(4))+'};\nassign ',1)
    (WORK/'composed/wrong-mask.v').write_text(text)
    run('control-compile','iverilog',['-g2001','-DSYNTHESIS','-s','book_bench','-o','composed/control.vvp',*vfiles[:-1],'composed/wrong-mask.v','composed/bench.v'])
    text=run('control-detect','vvp',['composed/control.vvp','+VECTORS=vectors/book-program.txt'],expected=1)
    if 'native replay mismatch' not in text:raise RuntimeError('Wiring control failed at the wrong gate')
    run('route-ooc','nextpnr-ecp5',['--45k','--speed','6','--package','CABGA381','--out-of-context','--freq','25','--seed','1','--json','composed/ecp5.json','--report','composed/route-report.json','--write','composed/routed.json'],timeout=600)
    route=json.loads((WORK/'composed/route-report.json').read_text())
    if route['fmax']['Clock']['achieved']<25:raise RuntimeError('Exploratory internal timing goal failed')
    if inputs()!=before or tool_inputs(root)!=tools:raise RuntimeError('Qualification inputs changed during execution')
    versions={}
    for tool,a in [('yosys',['-V']),('iverilog',['-V']),('vvp',['-V']),('ghdl',['--version']),('nextpnr-ecp5',['--version'])]:versions[tool]=run('version-'+tool,tool,a).splitlines()[:3]
    assets = json.loads((HERE/'Runner'/'obj/project.assets.json').read_text())
    runtime_package = next(name for name in assets["libraries"] if name.startswith("CSharpHDL.Runtime/"))
    report=dict(schema='book.rv32i.eda-evidence.v1',date=date.today().isoformat(),sdk=runtime_package,verificationInputs=before,tools=tools,versions=versions,exports=exports,composition=composition,
        native=native,replays=replay,primitiveCounts=dict(counts),primitiveModelHashes=primitive_hashes,rootClockVerifiedFlipflops=len(flops),compileWarnings=warnings,
        structuralControl=dict(compiled=True,detected=True,kind='reversed-MMIO-byte-mask'),route=dict(mode='out-of-context',device='LFE5U-45F',package='CABGA381',speed=6,targetMHz=25,seed=1,fmax=route['fmax'],utilization=route['utilization'],fullBoardTimingQualified=False),
        artifactHashes={p:sha(WORK/p) for p in ['composed/system.v','composed/system.vhd','composed/structural.json','composed/generic.json','composed/generic.v','composed/ecp5.json','composed/ecp5.v','composed/routed.json','composed/route-report.json']},receipts=receipts,
        scope=dict(nativeSimulation=True,hdlSimulation=True,synthesis=True,ecp5Mapping=True,outOfContextPlaceAndRoute=True,boardPinConstraints=False,externalMemoryImplementation=False,fullSetupHoldSTA=False,hardwareProgramming=False))
    (WORK/'results.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS FULL EDA',dict(counts),route['fmax'],flush=True)
if __name__=='__main__':main()
