"""Record actual current-SDK frames only after independent ISA/bus comparisons."""
import hashlib
import json
from pathlib import Path
import selectors
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'rv32i-core'))
from transport import Native
from verify import Run
from programs import suite

class Recorder(Native):
    def __init__(self,dotnet):
        self.process=subprocess.Popen([dotnet,str(HERE/'Native/bin/Debug/net10.0/Native.dll'),str(HERE.parent)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        self.selector=selectors.DefaultSelector();self.selector.register(self.process.stdout,selectors.EVENT_READ)
        self.ready=self.receive(600)
        if self.ready.get('type')!='ready':raise RuntimeError('Current SDK native compilation failed')
        for name,digest in self.ready['sourceHashes'].items():
            if hashlib.sha256((HERE.parent/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Native source mismatch')
        ports=json.loads((HERE.parent/'rv32i-core/ports.json').read_text())
        self.inputs=ports['systemInputs'];self.outputs=ports['systemOutputs'];self.rows=[];self.current={}
    def call(self,command,**kwargs):
        result=super().call(command,**kwargs)
        if command in ['start','step']:
            if command=='start':self.current={};self.rows=[]
            self.current.update(kwargs['inputs'])
            inputs=''.join(self.current[k] for k in self.inputs)
            outputs=''.join(result['post']['values'][k] for k in self.outputs)
            if set(inputs+outputs)-{'0','1'}:raise RuntimeError('Replay left binary qualification profile')
            self.rows.append(inputs+' '+outputs+'\n')
        return result

def record(dotnet,cases=None):
    work=HERE/'.work/vectors';work.mkdir(parents=True,exist_ok=True);records=[]
    with Recorder(dotnet) as native:
        for case in cases or suite():
            r=Run(native,case).execute();p=work/(case['name']+'.txt');p.write_text(''.join(native.rows))
            r.update(vectorFile=p.name,vectorRows=len(native.rows),vectorSha256=hashlib.sha256(p.read_bytes()).hexdigest());records.append(r)
            print('CURRENT_NATIVE',case['name'],r['checks'],flush=True)
        ready=native.ready
    report=dict(schema='book.rv32i.current-native-replay.v1',sourceHashes=ready['sourceHashes'],results=records,inputOrder=list(native.inputs),outputOrder=list(native.outputs))
    (work/'index.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--dotnet',default='dotnet');p.add_argument('--case',action='append');a=p.parse_args()
    cases=suite()
    if a.case:
        unknown=set(a.case)-{x['name'] for x in cases}
        if unknown:p.error('Unknown case: '+str(unknown))
        cases=[x for x in cases if x['name'] in a.case]
    r=record(a.dotnet,cases);print('PASS',len(r['results']),'current-SDK native programs',sum(x['checks'] for x in r['results']),'independent checks')
