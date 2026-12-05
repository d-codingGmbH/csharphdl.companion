"""HDL replay benches use native half-edge vectors; no ISA runs in these benches."""
import json
from pathlib import Path


def benches(here):
    here=Path(here);work=here/'.work';out=work/'composed';ports=json.loads((here.parent/'rv32i-kern/ports.json').read_text())
    ins=ports['systemInputs'];outs=ports['systemOutputs']
    def width(t):return 1 if t=='Logic4' else int(t.split('W')[1].split('>')[0])
    iw=sum(map(width,ins.values()));ow=sum(map(width,outs.values()))
    def decl(t):return '' if t=='Logic4' else '['+str(width(t)-1)+':0] '
    v=['`timescale 1ns/1ps','module book_bench;']
    v+=['reg '+decl(t)+name+';' for name,t in ins.items()];v+=['wire '+decl(t)+name+';' for name,t in outs.items()]
    v+=['book_rv32i dut ('+', '.join('.'+k+'('+k+')' for k in list(ins)+list(outs))+');',
         f'reg [{iw-1}:0] inputs;',f'reg [{ow-1}:0] expected;', 'reg [8191:0] vectorfile;','integer fd, count, rows;','initial begin',
         'if (!$value$plusargs("VECTORS=%s",vectorfile)) $fatal(1,"missing vectors");',
         'fd=$fopen(vectorfile,"r");if(!fd)$fatal(1,"cannot open vectors");rows=0;',
         'while(!$feof(fd)) begin', 'count=$fscanf(fd,"%b %b\\n",inputs,expected);',
         'if(count!=2)$fatal(1,"invalid complete vector");',
         '{'+','.join(ins)+'}=inputs; #5;',
         'if ({'+','.join(outs)+'} !== expected) begin $display("MISMATCH row=%0d expected=%b actual=%b",rows,expected,{'+','.join(outs)+'}); $fatal(1,"native replay mismatch");end',
         'rows=rows+1;end','$fclose(fd);$display("PASS REPLAY %0d",rows);$finish;end','endmodule']
    (out/'bench.v').write_text('\n'.join(v)+'\n')
    def htype(t):return 'std_ulogic' if t=='Logic4' else 'std_ulogic_vector('+str(width(t)-1)+' downto 0)'
    h=['library ieee;use ieee.std_logic_1164.all;use std.textio.all;use std.env.all;',
       'entity book_bench is generic(VectorFile:string;SynthesisMode:boolean:=false);end entity;',
       'architecture replay of book_bench is']
    h+=['signal '+name+':'+htype(t)+" := "+("'X'" if t=='Logic4' else "(others=>'X')")+';' for name,t in {**ins,**outs}.items()]
    h+=['begin','dut:entity work.book_rv32i generic map(chdl_m17_synthesis=>SynthesisMode) port map('+', '.join(k+'=>'+k for k in list(ins)+list(outs))+');',
        'process file vectors:text open read_mode is VectorFile;variable row:line;',
        f'variable inputs:bit_vector({iw-1} downto 0);variable expected:bit_vector({ow-1} downto 0);variable rows:natural:=0;',
        'begin while not endfile(vectors) loop readline(vectors,row);read(row,inputs);read(row,expected);']
    cursor=iw
    for name,t in ins.items():
        w=width(t);cursor-=w;expr=f'inputs({cursor})' if t=='Logic4' else f'inputs({cursor+w-1} downto {cursor})'
        h.append(name+' <= '+('to_stdulogic('+expr+')' if t=='Logic4' else 'to_stdulogicvector('+expr+')')+';')
    h+=['wait for 5 ns;', 'assert ('+' & '.join(outs)+') = to_stdulogicvector(expected) report "native replay mismatch row=" & integer\'image(rows) severity failure;',
        'rows:=rows+1;end loop;report "PASS REPLAY " & integer\'image(rows);stop;wait;end process;end architecture;']
    (out/'bench.vhd').write_text('\n'.join(h)+'\n');return dict(inputWidth=iw,outputWidth=ow)
if __name__=='__main__':print(benches(Path(__file__).resolve().parent))
