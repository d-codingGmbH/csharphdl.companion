"""Aggregate the reset, typed arithmetic and sampled control hardware checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def records(selected, report):
    examples=Path(__file__).resolve().parent.parent
    records=[]
    for entry in selected:
        group=report['results'][entry['group']]
        identity=group['identity'];digest=hashlib.sha256((examples/entry['source']).read_bytes()).hexdigest()
        assert identity['sourceHashes'][entry['source']]==digest
        records.append(dict(schema='book.csharp-hdl.native-check.v1',id=entry['id'],profile=entry['profile'],status='pass',
            scenarios=group['scenarios'],checks=group['checks'],compiledSourceConfigurations=1,currentSourceVerified=True,
            sourceSha256=digest,casesSha256=hashlib.sha256(json.dumps(report['verificationInputs'],sort_keys=True).encode()).hexdigest(),
            casesFingerprintKind='current-inputs-v1',evidence='aktuelle-listings-nachweise.json',hdlRoutes=len(group['routes']),deviceActions=0))
    return records


def run(dotnet,no_build,selected,tool_root):
    here=Path(__file__).resolve().parent.parent/'aktuelle-listings'
    command=[sys.executable,str(here/'check.py'),'--dotnet',dotnet,'--tool-root',str(tool_root)]
    if no_build:command.append('--no-build')
    subprocess.run(command,check=True)
    return records(selected,json.loads((here/'.work/results.json').read_text()))
