"""Connect the complete-core native runner to the book-wide example check."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def run(dotnet,no_build,selected):
    examples=Path(__file__).resolve().parent.parent;core=examples/'rv32i-core'
    groups={e['group'] for e in selected}
    args=[sys.executable,str(core/'check.py'),'--dotnet',dotnet]
    if no_build:args.append('--no-build')
    if groups=={'book'}:args+=['--case','book-program']
    elif groups=={'bus'}:args.append('--bus-only')
    subprocess.run(args,check=True)
    report=json.loads((core/'.work/results.json').read_text());records=[]
    for entry in selected:
        if entry['group']=='bus':
            data=[report['bus']];checks=report['bus']['checks'];scenarios=1
        else:
            data=[r for r in report['results'] if entry['group']=='core' or r['name']=='book-program']
            checks=sum(r['checks'] for r in data);scenarios=len(data)
        records.append(dict(schema='book.csharp-hdl.native-check.v1',id=entry['id'],profile=entry['profile'],status='pass',scenarios=scenarios,checks=checks,
            compiledSourceConfigurations=1,currentSourceVerified=True,hdlInvocations=0,deviceActions=0,
            sourceSha256=hashlib.sha256((examples/entry['source']).read_bytes()).hexdigest(),
            casesSha256=hashlib.sha256(json.dumps({'group':entry['group'],'programs':report['casesSha256'],'inputs':report['verifierInputs']},sort_keys=True).encode()).hexdigest(),
            casesFingerprintKind='core-inputs-and-group-v1',
            evidence='rv32i-kern-nachweise.json'))
    return records
