#!/usr/bin/env python3
"""Build the real generator harness, then compare native execution to independent cases."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
from oracles import suite
from controls import jobs
import core_examples
import practice_examples
import current_examples
ROOT=Path(__file__).resolve().parent
EXAMPLES=ROOT.parent

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--dotnet',default='dotnet');parser.add_argument('--id',action='append');parser.add_argument('--tool-root',default=os.environ.get('BOOK_EDA_TOOL_ROOT'));parser.add_argument('--no-build',action='store_true');parser.add_argument('--controls-only',action='store_true')
 args=parser.parse_args();entries=json.loads((ROOT/'native-examples.json').read_text())
 unknown=set(args.id or [])-{e['id'] for e in entries}
 if unknown:parser.error('Unknown example ID: '+', '.join(sorted(unknown)))
 work=ROOT/'.work';work.mkdir(exist_ok=True)
 if not args.no_build:
  subprocess.run([args.dotnet,'restore','Harness/Harness.csproj'],cwd=ROOT,check=True,capture_output=True,text=True)
  p=subprocess.run([args.dotnet,'build','Harness/Harness.csproj','--no-restore'],cwd=ROOT,check=True,capture_output=True,text=True)
 records=[];controls=[]
 selected=[e for e in entries if not args.id or e['id'] in args.id]
 for entry in ([] if args.controls_only else entries):
  if args.id and entry['id'] not in args.id:continue
  if entry.get('runner'):continue
  job={k:entry[k] for k in ('id','source','model','profile')};job['cases']=suite(entry['id'])
  path=work/(entry['id']+'.json');path.write_text(json.dumps(job))
  result=subprocess.run([args.dotnet,'Harness/bin/Debug/net10.0/Harness.dll',str(EXAMPLES),str(path)],cwd=ROOT,capture_output=True,text=True,timeout=600)
  if result.returncode:raise RuntimeError(entry['id']+' native failure:\n'+result.stdout[-500:]+'\n'+result.stderr[-5000:])
  record=json.loads(result.stdout);record['casesSha256']=hashlib.sha256(path.read_bytes()).hexdigest();record['sourceSha256']=hashlib.sha256((EXAMPLES/entry['source']).read_bytes()).hexdigest();records.append(record)
  print(entry['id'],record['scenarios'],'scenarios',record['checks'],'checks',flush=True)
 if not args.controls_only:
  custom=[e for e in selected if e.get('runner')=='rv32i-core']
  if custom:records.extend(core_examples.run(args.dotnet,args.no_build,custom))
  practice=[e for e in selected if e.get('runner')=='practical-listings']
  if practice:
   if not args.tool_root:parser.error('Practice listings require --tool-root OSS_CAD_SUITE or BOOK_EDA_TOOL_ROOT')
   records.extend(practice_examples.run(args.dotnet,args.no_build,practice,args.tool_root))
  current=[e for e in selected if e.get('runner')=='applied-listings']
  if current:
   if not args.tool_root:parser.error('Current listings require --tool-root OSS_CAD_SUITE')
   records.extend(current_examples.run(args.dotnet,args.no_build,current,args.tool_root))
 for name,job,expected in jobs(entries):
  if args.id and job['id'] not in args.id:continue
  path=work/('control-'+name+'.json');path.write_text(json.dumps(job))
  result=subprocess.run([args.dotnet,'Harness/bin/Debug/net10.0/Harness.dll',str(EXAMPLES),str(path)],cwd=ROOT,capture_output=True,text=True,timeout=600)
  output=result.stdout+'\n'+result.stderr
  if result.returncode==0 or expected.lower() not in output.lower():raise RuntimeError('Control did not fail at expected gate: '+name+'\n'+output[-3500:])
  controls.append({'name':name,'id':job['id'],'expectedFinding':expected,'detected':True})
  print('CONTROL',name,'detected',flush=True)
 assets = json.loads((ROOT/'Harness'/'obj/project.assets.json').read_text())
 runtime_package = next(name for name in assets["libraries"] if name.startswith("CSharpHDL.Runtime/"))
 (work/'results.json').write_text(json.dumps({'sdk':runtime_package,'results':records,'controls':controls},indent=2)+'\n')
 print('PASS:',len(records),'native book examples',sum(r['checks'] for r in records),'checks;',len(controls),'detected controls')
if __name__=='__main__':main()
