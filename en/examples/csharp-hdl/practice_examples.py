"""Route new hardware entries to the independently checked practice workflow."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def records(selected,report):
    examples=Path(__file__).resolve().parent.parent
    result=[]
    for entry in selected:
        group=report['results'][entry['group']]
        actual=group['target'] if entry['id']=='EX-111' else group
        identity=actual['identity']
        source_hash=hashlib.sha256((examples/entry['source']).read_bytes()).hexdigest()
        if identity['sourceHashes'][entry['source']]!=source_hash:raise RuntimeError('Source drift before aggregation')
        result.append(dict(schema='book.csharp-hdl.native-check.v1',id=entry['id'],profile=entry['profile'],status='pass',
            scenarios=1 if entry['id']=='EX-111' else group['scenarios'],checks=actual['checks'],compiledSourceConfigurations=1,
            currentSourceVerified=True,sourceSha256=source_hash,
            casesSha256=hashlib.sha256(json.dumps({'inputs':report['verificationInputs'],'group':entry['group'],'id':entry['id']},sort_keys=True).encode()).hexdigest(),
            casesFingerprintKind='practice-inputs-and-group-v1',evidence='praxis-listings-nachweise.json',
            hdlRoutes=len(actual['routes']),deviceActions=0))
    return result


def run(dotnet,no_build,selected,tool_root):
    here=Path(__file__).resolve().parent.parent/'practical-listings'
    args=[sys.executable,str(here/'check.py'),'--dotnet',dotnet,'--tool-root',str(tool_root)]
    if no_build:args.append('--no-build')
    for group in sorted({e['group'] for e in selected}):args+=['--section',group]
    subprocess.run(args,check=True)
    return records(selected,json.loads((here/'.work/results.json').read_text()))
