#!/usr/bin/env python3
"""Reproducible IDE lab: ordinary build, native counter checks and real HDL export."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EXAMPLES=HERE.parent
WORK=HERE/'.work'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def counter_case():
    count=0;steps=[];sequence=[]
    # Reset, advance, hold, wrap and reset priority all have independent goals.
    for i,(reset,enable) in enumerate([(1,1),(0,1),(0,1),(0,0),(0,1),(0,1),(0,1),(0,1),(1,1),(0,1)]):
        steps.append(dict(time=(2*i+1)*10000000,set=dict(Clock=0,Reset=reset,Enable=enable)))
        old=count;count=0 if reset else (count+1)%6 if enable else count
        steps.append(dict(time=(2*i+2)*10000000,set=dict(Clock=1),before=dict(Count=old),expect=dict(Count=count)))
        sequence.append(count)
    return dict(inputs=dict(Clock=0,Reset=1,Enable=1),expect=dict(Count=0),steps=steps),sequence


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--dotnet',default='dotnet');parser.add_argument('--action',choices=['build','simulate','export','all'],default='all');args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    files=[HERE/'run.py',HERE/'Counter.csproj',HERE/'global.json',EXAMPLES/'rtl-register/Hardware.cs',EXAMPLES/'csharp-hdl/Widths.cs',EXAMPLES/'Directory.Packages.props']+list((EXAMPLES/'practical-listings/Runner').glob('*.cs'))+list((EXAMPLES/'practical-listings/Runner').glob('*.csproj'))
    before={str(p.relative_to(ROOT)):sha(p) for p in sorted(files)};receipts=[]
    def run(name,argv,expected=0):
        p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=120)
        raw=(p.stdout+p.stderr).replace(str(ROOT),'<BOOK>')
        if Path(args.dotnet).is_absolute():
            raw=raw.replace(str(Path(args.dotnet).parent),'<DOTNET>')
        path=WORK/(name+'.log');path.write_text(raw);receipts.append(dict(stage=name,exitCode=p.returncode,log=path.name,sha256=sha(path)))
        if p.returncode!=expected:raise RuntimeError(name+': '+raw[-2000:])
        return p.stdout
    for name in ['Counter.csproj','../practical-listings/Runner/Runner.csproj']:
        project=str((HERE/name).resolve());prefix='counter' if name=='Counter.csproj' else 'host'
        run(prefix+'-restore',[args.dotnet,'restore',project])
        run(prefix+'-build',[args.dotnet,'build',project,'--no-restore','--disable-build-servers','-m:1'])
    generated=list((HERE/'obj/generated').rglob('*.cs'))
    if not generated:raise RuntimeError('No actual generator output')
    results=dict(build=True,generatedSources=len(generated));identity=None
    if args.action!='build':
        case,sequence=counter_case()
        job=dict(sources=['rtl-register/Hardware.cs','csharp-hdl/Widths.cs'],model='Book.EX007.Hardware',profile='m17-v1')
        if args.action in ['simulate','all']:job['cases']=[case]
        if args.action in ['export','all']:job['export']=str(WORK/'export')
        def execute(name,payload,expected=0):
            path=WORK/(name+'-job.json');path.write_text(json.dumps(payload))
            text=run(name,[args.dotnet,str(EXAMPLES/'practical-listings/Runner/bin/Debug/net10.0/Runner.dll'),str(EXAMPLES),str(path)],expected)
            result=json.loads(text);(WORK/(name+'-result.json')).write_text(json.dumps(result,indent=2)+'\n');return result
        result=execute('counter',job);identity=result['identity']
        if 'cases' in job:
            assert result['status']=='pass' and result['result']['checks']==21
            results['native']=dict(checks=21,verifiedSequence=sequence)
            mutant={k:v for k,v in job.items() if k!='export'}
            mutant['replacements']={'rtl-register/Hardware.cs':{'Hw.Equal(q, Hw.U<W3>(5))':'Hw.Equal(q, Hw.U<W3>(4))'}}
            bad=execute('wrap-mutant',mutant,2)
            assert bad['status']=='mismatch' and bad['compiled'];results['compiledMutationDetected']=True
        if 'export' in job:
            meta=json.loads((WORK/'export/export.json').read_text());outputs={}
            for language in ['verilog','vhdl']:
                for file in meta[language]['files']:
                    path=WORK/'export'/language/file['path'];assert sha(path)==file['sha256'];outputs[str(path.relative_to(WORK))]=sha(path)
            results['exports']=outputs
    assert before=={str(p.relative_to(ROOT)):sha(p) for p in sorted(files)},'Lab inputs changed during execution'
    assets = json.loads((EXAMPLES/'practical-listings'/'Runner'/'obj/project.assets.json').read_text())
    runtime_package = next(name for name in assets["libraries"] if name.startswith("CSharpHDL.Runtime/"))
    report=dict(schema='book.ide-lab-evidence.v1',sdk=runtime_package,verificationInputs=before,results=results,identity=identity,receipts=receipts,scope=dict(native=args.action in ['simulate','all'],hdlExport=args.action in ['export','all'],externalHdlSimulation=False,deviceActions=0,ideUiExecution=False))
    (WORK/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print('BUILD PASS:',len(generated),'generated C# sources')
    if 'native' in results:print('NATIVE PASS:',results['native']['checks'],'comparisons; checked sequence',','.join(map(str,sequence)))
    if 'exports' in results:print('EXPORT PASS:',len(results['exports']),'identified Verilog/VHDL files')
if __name__=='__main__':main()
