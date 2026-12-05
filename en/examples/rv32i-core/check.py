#!/usr/bin/env python3
"""Compile and verify the full native RV32I/MMIO-1 book system."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from programs import suite
from transport import Native
from verify import Run
from bus_checks import run_bus
from mutations import run_mutants

HERE=Path(__file__).resolve().parent


def verifier_inputs():
    files=list(HERE.glob('*.py'))+[HERE/'ports.json',HERE/'sources.json',HERE/'global.json',
        HERE/'Runner/Program.cs',HERE/'Runner/Runner.csproj',
        HERE.parent/'rv32i-isa-reference/isa_reference.py',HERE.parent/'lp02-program-oracle/expectations.json',
        HERE.parent/'rv32i-instruction-matrix/matrix.json',HERE.parent/'Directory.Packages.props']
    files += [HERE.parent/name for name in json.loads((HERE/'sources.json').read_text())]
    return {p.relative_to(HERE.parent).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--dotnet',default='dotnet');parser.add_argument('--no-build',action='store_true');parser.add_argument('--case',action='append');parser.add_argument('--mutation',type=Path);parser.add_argument('--controls',action='store_true');parser.add_argument('--controls-only',action='store_true');parser.add_argument('--bus-only',action='store_true')
    args=parser.parse_args();inputs=verifier_inputs();cases=suite()
    if args.case:
        unknown=set(args.case)-{c['name'] for c in cases}
        if unknown:parser.error('Unknown case: '+', '.join(sorted(unknown)))
        cases=[c for c in cases if c['name'] in args.case]
    if not args.no_build:
        subprocess.run([args.dotnet,'restore','Runner/Runner.csproj'],cwd=HERE,check=True,capture_output=True,text=True)
        subprocess.run([args.dotnet,'build','Runner/Runner.csproj','--no-restore'],cwd=HERE,check=True,capture_output=True,text=True)
    configuration=json.loads(args.mutation.read_text()) if args.mutation else None
    records=[];bus=None;controls=[]
    with Native(args.dotnet,configuration) as native:
        for case in ([] if args.controls_only or args.bus_only else cases):
            record=Run(native,case).execute();records.append(record);print(case['name'],record['retirements'],'retirements',record['checks'],'checks',flush=True)
        assets = json.loads((HERE/'Runner'/'obj/project.assets.json').read_text())
        runtime_package = next(name for name in assets["libraries"] if name.startswith("CSharpHDL.Runtime/"))
        report=dict(schema='book.rv32i.native.v1',sdk=runtime_package,sourceHashes=native.ready['sourceHashes'],profile='m17-v1',casesSha256=hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest(),results=records,hdlInvocations=0,deviceActions=0)
    if not args.case and not args.mutation:
        with Native(args.dotnet,{'subset':['csharp-hdl/Widths.cs','rv32i-core/SystemBus.cs']}) as bus_native:bus=run_bus(bus_native);print('BUS',bus['checks'],'checks',flush=True)
    if args.controls or args.controls_only or (not args.case and not args.mutation and not args.bus_only):controls=run_mutants(args.dotnet,suite())
    covered={name for record in records for name in record['instructions']}
    for record in records:
        if record['trap'] and record['trap']['cause']=='breakpoint':covered.add('EBREAK')
        if record['trap'] and record['trap']['cause']=='environment-call':covered.add('ECALL')
    if records and not args.case and not args.mutation:
        expected={row['mnemonic'] for row in json.loads((HERE.parent/'rv32i-instruction-matrix/matrix.json').read_text())['family_matrix']}
        if covered!=expected:raise RuntimeError('Missing native instruction coverage: '+str(expected-covered))
    if verifier_inputs()!=inputs:raise RuntimeError('Verification inputs changed during execution')
    report.update(bus=bus,controls=controls,instructionCoverage=sorted(covered),clockPeriodNs=10,binaryISAProfile=True,verifierInputs=inputs)
    if bus:report['busSourceHashes']={key:native.ready['sourceHashes'][key] for key in ['csharp-hdl/Widths.cs','rv32i-core/SystemBus.cs']}
    work=HERE/'.work';work.mkdir(exist_ok=True);(work/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS',len(records),'native RV32I programs',sum(r['checks'] for r in records),'checks',sum(r['retirements'] for r in records),'retirements;',len(controls),'detected source mutants')
if __name__=='__main__':main()
