"""JSON-lines transport to the real generator/native simulator process."""
import hashlib
import json
from pathlib import Path
import selectors
import subprocess

HERE=Path(__file__).resolve().parent
EXAMPLES=HERE.parent


class Native:
    def __init__(self,dotnet,configuration=None):
        self.configuration=configuration;self.work=HERE/'.work';self.work.mkdir(exist_ok=True)
        args=[dotnet,str(HERE/'Runner/bin/Debug/net10.0/Runner.dll'),str(EXAMPLES)]
        if configuration:
            path=self.work/'configuration.json';path.write_text(json.dumps(configuration));args.append(str(path))
        self.process=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        self.selector=selectors.DefaultSelector();self.selector.register(self.process.stdout,selectors.EVENT_READ)
        self.ready=self.receive(600)
        if self.ready.get('type')!='ready':raise RuntimeError('NATIVE_COMPILE_FAILURE '+str(self.ready))
        for name,digest in self.ready['sourceHashes'].items():
            text=(EXAMPLES/name).read_text()
            if configuration and configuration.get('path')==name:text=text.replace(configuration['from'],configuration['to'])
            if hashlib.sha256(text.encode()).hexdigest()!=digest:raise RuntimeError('Source identity mismatch: '+name)
    def receive(self,timeout=60):
        if not self.selector.select(timeout):raise TimeoutError('Native transport timeout')
        line=self.process.stdout.readline()
        if not line:raise RuntimeError('Native runner exited: '+self.process.stderr.read()[-2500:])
        data=json.loads(line)
        if data.get('type')=='error':raise RuntimeError('NATIVE_EXECUTION_FAILURE '+data['message'])
        for key in ['pre','post']:
            if data.get(key) and (not data[key]['complete'] or data[key]['sourceMode']!='CurrentCatalogVerified'):
                raise RuntimeError('Incomplete or source-unverified native frame')
        return data
    def call(self,command,**kwargs):
        self.process.stdin.write(json.dumps({'command':command,**kwargs})+'\n');self.process.stdin.flush()
        return self.receive()
    def start(self,inputs,model='Book.LP02.Hardware'):
        return self.call('start',model=model,inputs={k:encode(v,width) for k,(v,width) in inputs.items()})['post']
    def step(self,inputs):return self.call('step',inputs={k:encode(v,width) for k,(v,width) in inputs.items()})
    def close(self):
        if self.process.poll() is None:
            self.process.stdin.write('{"command":"quit"}\n');self.process.stdin.flush()
            try:self.process.wait(timeout=20)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
        self.selector.close();self.process.stdin.close();self.process.stdout.close();self.process.stderr.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()


def encode(value,width):
    if type(value) is not int or not 0<=value<(1<<width):raise ValueError('Out-of-range stimulus')
    return format(value,f'0{width}b')


def values(frame):
    if any(set(v)-{'0','1'} for v in frame['values'].values()):raise ValueError('ISA test left its binary profile')
    return {k:int(v,2) for k,v in frame['values'].items()}


def registers(frame):return [int(v,2) for v in frame['registers']]
