"""Independent port replay with stable data before atomic clock/reset events."""
import json
from pathlib import Path


def replay(tools, directory, frames, name, *, verilog_files=None, top=None, extra=()):
    directory = Path(directory)
    meta = json.loads((directory / 'export.json').read_text())
    ports = meta['ports']; inputs = {n:p for n,p in ports.items() if p['input']}
    outputs = {n:p for n,p in ports.items() if not p['input']}
    asynchronous = meta['identity']['profile'] == 'async-register-reset-v1'
    controls = [n for n in inputs if n.startswith('Clock') or asynchronous and n.startswith('Reset')]
    data = [n for n in inputs if n not in controls]
    width = sum(p['width'] for p in outputs.values())
    records = []
    languages = ['verilog'] if verilog_files is not None else ['verilog','vhdl']
    for language in languages:
        unit = top or meta[language]['top']
        if language == 'verilog':
            lines = ['`timescale 1ns/1ps','module book_bench;']
            lines += [('reg ' if p['input'] else 'wire ') + f"[{p['width']-1}:0] {n};" for n,p in ports.items()]
            lines += [unit + ' dut(' + ','.join('.'+p['verilog']+'('+n+')' for n,p in ports.items()) + ');','initial begin']
            for index, frame in enumerate(frames):
                for n in data:lines += [f"{n}={inputs[n]['width']}'b{frame['values'][n]};"]
                lines += ['#2;']
                if controls:lines += ['{'+','.join(controls)+f"}}={len(controls)}'b"+''.join(frame['values'][n] for n in controls)+';']
                lines += ['#2;']
                expected = ''.join(frame['values'][n] for n in outputs)
                lines += ['if ({'+','.join(outputs)+f"}} !== {width}'b{expected}) $fatal(1,\"BOOK_VALUE_MISMATCH row={index}\");"]
            lines += [f'$display("PASS CURRENT {len(frames)}");$finish;end endmodule']
            bench = tools.work / (name+'.v');bench.write_text('\n'.join(lines)+'\n')
            files = verilog_files or [directory/'verilog'/f['path'] for f in meta['verilog']['files']]
            tools.run(name+'-verilog-compile','iverilog',['-g2001','-s','book_bench','-o',name+'.vvp',*extra,*files,bench])
            log = tools.run(name+'-verilog','vvp',[name+'.vvp'])
        else:
            lines = ['library ieee;use ieee.std_logic_1164.all;use std.env.all;',
                     'entity book_bench is end;architecture replay of book_bench is']
            for n,p in ports.items():
                lines += [f"signal {n}:std_ulogic:='X';" if p['width']==1 else f"signal {n}:std_ulogic_vector({p['width']-1} downto 0):=(others=>'X');"]
            lines += ['begin','dut:entity work.'+unit+' port map('+','.join(p['vhdl']+'=>'+n for n,p in ports.items())+',chdl_observe=>open);','process begin']
            for index,frame in enumerate(frames):
                for n in data:lines += [n+' <= '+("'"+frame['values'][n]+"'" if inputs[n]['width']==1 else '"'+frame['values'][n]+'"')+';']
                lines += ['wait for 2 ns;']
                for n in controls:lines += [n+" <= '"+frame['values'][n]+"';"]
                expected=''.join(frame['values'][n] for n in outputs)
                lines += ['wait for 2 ns;assert ('+' & '.join(outputs)+') = "'+expected+'" report "BOOK_VALUE_MISMATCH row='+str(index)+'" severity failure;']
            lines += [f'report "PASS CURRENT {len(frames)}";stop;wait;end process;end;']
            bench=tools.work/(name+'.vhd');bench.write_text('\n'.join(lines)+'\n')
            files=sorted([directory/'vhdl'/f['path'] for f in meta['vhdl']['files']],key=lambda p:(0 if p.name=='chdl_rules.vhd' else 1))
            for i,f in enumerate([*files,bench]):tools.run(name+'-vhdl-analyze-'+str(i),'ghdl',['-a','--std=08',f])
            tools.run(name+'-vhdl-elaborate','ghdl',['-e','--std=08','book_bench'])
            log=tools.run(name+'-vhdl','ghdl',['-r','--std=08','book_bench','--assert-level=error'])
        if f'PASS CURRENT {len(frames)}' not in log:raise RuntimeError('Incomplete independent HDL replay')
        records.append(dict(language=language,frames=len(frames),bits=width*len(frames)))
    return records


def synthesize(tools, directory, name):
    directory=Path(directory);meta=json.loads((directory/'export.json').read_text())
    files=' '.join(str(directory/'verilog'/f['path']) for f in meta['verilog']['files'])
    script=f'read_verilog -DSYNTHESIS {files}; hierarchy -check -top {meta["verilog"]["top"]}; proc; opt; check -assert; write_json {directory/"generic.json"}'
    tools.run(name+'-synthesis','yosys',['-Q','-T','-p',script])
    modules=json.loads((directory/'generic.json').read_text())['modules']
    return {n:len(m['cells']) for n,m in modules.items()}
