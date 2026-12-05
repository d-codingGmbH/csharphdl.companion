"""Real LP-01 solver checks, separate from the SDK's closed formal recipes."""
import json
from pathlib import Path
from check import HERE,WORK,job,native


def model(tools,directory,name,defines=()):
    directory=Path(directory);meta=json.loads((directory/'export.json').read_text())
    ports=meta['ports'];order=['Clock','Reset','InValid','OutReady','InData','InReady','OutValid','OutData']
    wrapper=tools.work/(name+'-dut.v')
    wrapper.write_text('module book_dut(input wire Clock,Reset,InValid,OutReady,input wire [7:0] InData,output wire InReady,OutValid,output wire [7:0] OutData);\n'+meta['verilog']['top']+' dut('+','.join('.'+ports[n]['verilog']+'('+n+')' for n in order)+');endmodule\n')
    files=[str(directory/'verilog'/f['path']) for f in meta['verilog']['files']]+[str(wrapper),str(HERE/'hdl/lp01_properties.v')]
    script='read_verilog -formal -DSYNTHESIS '+' '.join('-D'+x for x in defines)+' '+' '.join(files)+'; prep -top book_formal; async2sync; chformal -lower; dffunmap; write_smt2 -wires '+name+'.smt2'
    tools.run(name+'-prepare','yosys',['-Q','-T','-p',script])
    return name+'.smt2'


def solve(tools,name,smt,mode=(),expected=0):
    # Explicit solver path avoids dependence on the caller's PATH.
    text=tools.run(name,'yosys-smtbmc',['-s','z3',*mode,'-t','8',smt],expected=expected)
    if ('Status: PASSED' if expected==0 else 'Status: FAILED') not in text:raise RuntimeError('Solver returned no conclusive requested status')
    return dict(stage=name,status='passed' if expected==0 else 'failed-as-expected',depth=8)


def qualify(dotnet,tools):
    config=job('measurement-station/Hardware.cs','Book.LP01.Hardware');config['export']=str(WORK/'formal-good');identity=native(dotnet,'formal-good',config)['identity']
    smt=model(tools,WORK/'formal-good','formal-good')
    checks=[solve(tools,'formal-bmc',smt),solve(tools,'formal-induction',smt,['-i']),solve(tools,'formal-cover',smt,['-c'])]
    bad=dict(config);bad['export']=str(WORK/'formal-bad');bad['replacements']={'measurement-station/Hardware.cs':{'Hw.U<W8>(255)':'Hw.U<W8>(254)'}}
    native(dotnet,'formal-bad',bad)
    checks.append(solve(tools,'formal-mutant',model(tools,WORK/'formal-bad','formal-bad'),expected=1))
    inactive=model(tools,WORK/'formal-good','formal-vacuous',['VACUOUS','ACTIVATION'])
    checks.append(solve(tools,'formal-vacuous-cover',inactive,['-c'],expected=1))
    consistency=model(tools,WORK/'formal-good','formal-consistency',['VACUOUS','CONSISTENCY'])
    checks.append(solve(tools,'formal-consistency-cover',consistency,['-c']))
    return dict(identity=identity,checks=checks,induction=True,unreachableActivationOnlyBoundedTo=8,assumptions=['binary two-state values','one canonical positive edge per solver step','reset at initial step'],sdkFormalRecipeUsed=False)
