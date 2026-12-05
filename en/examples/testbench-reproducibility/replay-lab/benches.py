"""Generate HDL benches from public export metadata and common input rows."""

INPUTS = ("Reset", "InValid", "OutReady", "InData")


def verilog(meta, rows):
    ports = meta["ports"]
    lines = ["`timescale 1fs/1fs", "module book_fifo_bench;"]
    for name, port in ports.items():
        kind = "reg" if port["input"] else "wire"
        width = f"[{port['width'] - 1}:0] " if port["width"] > 1 else ""
        lines.append(f"{kind} {width}{name};")
    mapping = ", ".join(f".{p['verilog']}({n})" for n, p in ports.items())
    lines += [f"{meta['verilog']['top']} dut({mapping});", "initial begin",
              "    Clock = 0; Reset = 0; InValid = 0; OutReady = 0; InData = 0;"]
    for edge, row in enumerate(rows):
        lines.append("    #8; " + " ".join(f"{name} = {row[name]};" for name in INPUTS))
        emit = f'$display("S {edge} %0d %b %b %b", $time, InReady, OutValid, OutData);'
        lines += ["    #1; " + emit, "    #1; Clock = 1;", "    #1; " + emit, "    #9; Clock = 0;"]
    return "\n".join([*lines, "    $finish;", "end", "endmodule", ""])


def vhdl(meta, rows):
    ports = meta["ports"]
    lines = ["library ieee;", "use ieee.std_logic_1164.all;", "use std.env.all;",
             "entity book_fifo_bench is end entity;", "architecture test of book_fifo_bench is"]
    for name, port in ports.items():
        width = port["width"]
        value = "std_ulogic := '0'" if width == 1 else f"std_ulogic_vector({width-1} downto 0) := (others => '0')"
        lines.append(f"    signal {name} : {value};")
    mapping = ", ".join(f"{p['vhdl']} => {n}" for n, p in ports.items())
    lines += ["begin", f"    dut: entity work.{meta['vhdl']['top']} port map ({mapping});",
              "    process begin"]
    for edge, row in enumerate(rows):
        lines.append("        wait for 8 fs;")
        for name in INPUTS:
            value = f'"{row[name]:08b}"' if name == "InData" else f"'{row[name]}'"
            lines.append(f"        {name} <= {value};")
        emit = (f'report "S {edge} " & integer\'image(now / 1 fs) & " " & '
                'to_string(InReady) & " " & to_string(OutValid) & " " & to_string(OutData);')
        lines += ["        wait for 1 fs; " + emit, "        wait for 1 fs; Clock <= '1';",
                  "        wait for 1 fs; " + emit, "        wait for 9 fs; Clock <= '0';"]
    return "\n".join([*lines, "        stop; wait;", "    end process;", "end architecture;", ""])
