"""Execute each genuine foreign unit; never substitute a Python IP model."""
import re
from pathlib import Path


def values(tools,examples):
    examples=Path(examples);results={}
    v=tools.work/'foreign-values.v'
    v.write_text('module book_values;reg [7:0] x;wire [7:0] y;integer i;xor8_verilog dut(x,y);initial begin for(i=0;i<256;i=i+1)begin x=i;#1;$display("IP %0d %0d",i,y);end $finish;end endmodule\n')
    tools.run('ip-verilog-compile','iverilog',['-g2001','-s','book_values','-o','ip.vvp',str(examples/'external-ip/xor8.v'),str(v)])
    results['verilog']=parse(tools.run('ip-verilog','vvp',['ip.vvp']))
    h=tools.work/'foreign-values.vhd'
    for generic in [False,True]:
        if generic:
            for f in ['xor_types.vhd','xor_generic.vhd']:
                tools.run('ip-library-'+f,'ghdl',['-a','--std=08','--work=teach_lib',str(examples/'external-ip-binding'/f)])
            context='library teach_lib;';unit='teach_lib.xor_generic(rtl) generic map(WIDTH=>8)'
        else:
            tools.run('ip-vhdl-analyze','ghdl',['-a','--std=08',str(examples/'external-ip/xor8.vhd')])
            context='';unit='work.xor8_vhdl(rtl)'
        h.write_text('library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use std.env.all;'+context+'entity book_values is end;architecture test of book_values is signal x,y:std_ulogic_vector(7 downto 0);begin dut:entity '+unit+' port map(x,y);process begin for i in 0 to 255 loop x<=std_ulogic_vector(to_unsigned(i,8));wait for 1 ns;report "IP " & integer\'image(i) & " " & integer\'image(to_integer(unsigned(y)));end loop;stop;wait;end process;end;')
        tag='ip-vhdl'+('-generic' if generic else '')
        tools.run(tag+'-bench','ghdl',['-a','--std=08',str(h)])
        tools.run(tag+'-elaborate','ghdl',['-e','--std=08','book_values'])
        results['generic' if generic else 'vhdl']=parse(tools.run(tag,'ghdl',['-r','--std=08','book_values','--assert-level=error']))
    if any(table!=results['verilog'] for table in results.values()):raise RuntimeError('Foreign units disagree')
    return results


def parse(text):
    rows=[(int(a),int(b)) for a,b in re.findall(r'IP (\d+) (\d+)',text)]
    if len(rows)!=256 or [a for a,b in rows]!=list(range(256)):raise RuntimeError('Incomplete foreign execution')
    if any(b!=255-a for a,b in rows):raise RuntimeError('Foreign arithmetic reference mismatch')
    return dict(rows)
