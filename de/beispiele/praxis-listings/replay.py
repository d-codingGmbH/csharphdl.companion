"""Replay source-verified native port frames in real HDL tools."""
import json
from pathlib import Path


def replay(tools, directory, frames, *, verilog_extra=(), vhdl_extra=(),
           vhdl_libraries=(), foreign=False, original=None):
    directory=Path(directory);meta=json.loads((directory/'export.json').read_text())
    ports=meta['ports'];ins={n:p for n,p in ports.items() if p['input']};outs={n:p for n,p in ports.items() if not p['input']}
    if foreign: ins.pop('ForeignY'); outs.pop('ForeignX')
    name=directory.name+("-"+original["verilog"]["top"] if original else "")+("-generic" if vhdl_libraries else "")
    vector=tools.work/(name+'-vectors.txt')
    vector.write_text(''.join(''.join(format(f['values'][n],f"0{p['width']}b") for n,p in ins.items())+' '+''.join(format(f['values'][n],f"0{p['width']}b") for n,p in outs.items())+'\n' for f in frames))
    iw=sum(p['width'] for p in ins.values());ow=sum(p['width'] for p in outs.values())
    vf=[str(directory/'verilog'/f['path']) for f in meta['verilog']['files']]
    hf=[str(directory/'vhdl'/f['path']) for f in meta['vhdl']['files']]
    routes=[]
    for lang in ['verilog','vhdl']:
        top=original[lang]['top'] if original else meta[lang]['top']
        mapping={n:n if original else p[lang] for n,p in ports.items()}
        if lang=='verilog':
            v=['`timescale 1ns/1ps','module book_bench;']
            v += [('reg ' if p['input'] else 'wire ')+f"[{p['width']-1}:0] {n};" for n,p in ports.items()]
            v += [top+(original['verilog'].get('generic','') if original else '')+' dut('+','.join('.'+mapping[n]+'('+n+')' for n in ports)+');']
            if foreign:v += ['xor8_verilog ip(.x(ForeignX),.y(ForeignY));']
            # The foreign return is driven only by the HDL instance, never the bench.
            if foreign:v=[x.replace('reg [7:0] ForeignY;','wire [7:0] ForeignY;') for x in v]
            v += [f'reg [{iw-1}:0] inputs;',f'reg [{ow-1}:0] expected;', 'integer fd,count,rows;initial begin',
                  'fd=$fopen("'+str(vector)+'","r");if(!fd)$fatal(1,"vectors missing");rows=0;',
                  'while(!$feof(fd))begin count=$fscanf(fd,"%b %b\\n",inputs,expected);if(count!=2)$fatal(1,"vector format");',
                  '{'+','.join(ins)+'}=inputs;#5;',
                  'if({'+','.join(outs)+'}!==expected)$fatal(1,"native replay mismatch row=%0d",rows);rows=rows+1;end',
                  '$display("PASS REPLAY %0d",rows);$finish;end endmodule']
            bench=tools.work/(name+'-bench.v');bench.write_text('\n'.join(v)+'\n')
            for synth in [False,True] if not original else [False]:
                tag=name+'-'+lang+('-synthesis' if synth else '-logical');binary=tag+'.vvp'
                files=original[lang]['files'] if original else vf
                options=original[lang].get('options',[]) if original else []
                tools.run(tag+'-compile','iverilog',['-g2001',*(['-DSYNTHESIS'] if synth else []),*options,'-s','book_bench','-o',binary,*files,*verilog_extra,str(bench)])
                text=tools.run(tag,'vvp',[binary])
                if 'PASS REPLAY '+str(len(frames)) not in text:raise RuntimeError('Incomplete HDL replay')
                routes.append(dict(route=tag,frames=len(frames),checkedBits=len(frames)*ow))
        else:
            h=['library ieee;use ieee.std_logic_1164.all;use std.textio.all;use std.env.all;']
            h += ['library '+lib+';' for lib in vhdl_libraries]
            h += ['entity book_bench is generic(SynthesisMode:boolean:=false);end;','architecture replay of book_bench is']
            h += [(f"signal {n}:std_ulogic:='X';" if p['width']==1 else f"signal {n}:std_ulogic_vector({p['width']-1} downto 0):=(others=>'X');") for n,p in ports.items()]
            generic=original['vhdl'].get('generic','') if original else ' generic map(chdl_m17_synthesis=>SynthesisMode)'
            h += ['begin','dut:entity work.'+top+generic+' port map('+','.join(mapping[n]+'=>'+n for n in ports)+');']
            if foreign:
                entity='teach_lib.xor_generic(rtl)' if vhdl_libraries else 'work.xor8_vhdl(rtl)'
                generic=' generic map(WIDTH=>8)' if vhdl_libraries else ''
                h+=['ip:entity '+entity+generic+' port map(x=>ForeignX,y=>ForeignY);']
            h += ['process file vectors:text open read_mode is "'+str(vector)+'";variable row:line;',
                  f'variable inputs:bit_vector({iw-1} downto 0);variable expected:bit_vector({ow-1} downto 0);variable rows:natural:=0;',
                  'begin while not endfile(vectors)loop readline(vectors,row);read(row,inputs);read(row,expected);']
            cursor=iw
            for n,p in ins.items():
                w=p['width'];cursor-=w;h += [f'{n}<=to_stdulogic(inputs({cursor}));' if w==1 else f'{n}<=to_stdulogicvector(inputs({cursor+w-1} downto {cursor}));']
            h += ['wait for 5 ns;assert ('+' & '.join(outs)+')=to_stdulogicvector(expected) report "native replay mismatch" severity failure;',
                  'rows:=rows+1;end loop;report "PASS REPLAY " & integer\'image(rows);stop;wait;end process;end;']
            bench=tools.work/(name+'-bench.vhd');bench.write_text('\n'.join(h)+'\n')
            files=original[lang]['files'] if original else sorted(hf,key=lambda p: (0 if p.endswith('/chdl_rules.vhd') else 1 if p.endswith('/chdl_m15_rules.vhd') else 2))
            # Analyze genuine dependencies before the unit that uses them.
            for i,f in enumerate([*vhdl_extra,*files,str(bench)]):tools.run(name+'-vhdl-analyze-'+str(i),'ghdl',['-a','--std=08',str(f)])
            tools.run(name+'-vhdl-elaborate','ghdl',['-e','--std=08','book_bench'])
            for synth in [False,True] if not original else [False]:
                tag=name+'-'+lang+('-synthesis' if synth else '-logical')
                text=tools.run(tag,'ghdl',['-r','--std=08','book_bench','-gSynthesisMode='+str(synth).lower(),'--assert-level=error'])
                if 'PASS REPLAY '+str(len(frames)) not in text:raise RuntimeError('Incomplete HDL replay')
                routes.append(dict(route=tag,frames=len(frames),checkedBits=len(frames)*ow))
    return routes
