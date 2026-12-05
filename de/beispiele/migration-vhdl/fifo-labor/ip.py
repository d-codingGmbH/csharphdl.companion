"""Preserved VHDL IP between a native C# HDL driver and observer."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from check import DOTNET, GHDL, LAB_DIR, build_host, run


def sources(w):
    modules = []
    for role in ("Driver", "Observer"):
        modules.append(f"""[Module]
public class {role} {{
    public Input<Bits<Width>> Pin;
    public Output<Bits<Width>> Pout;
    [Combinational]
    public void Pass() {{
        Hw.Drive(Pout, Hw.Read(Pin));
    }}
}}
""")
    return f"using CSharpHDL;\nnamespace Boundary;\n[BitWidth({w})] public readonly struct Width : IWidth {{ }}\n" + "\n".join(modules)


def testbench(w, bias, words, architecture):
    body = []
    for bits in words:
        body += [f'x <= "{bits}"; wait for 2 ns;', "clk <= '1'; wait for 2 ns;",
                 "capture; clk <= '0'; wait for 2 ns;"]
    return f"""library ieee;
use ieee.std_logic_1164.all;
use std.textio.all;
library model_lib;
entity ipbench is end entity;
architecture verify of ipbench is
  signal clk : std_logic := '0';
  signal x, y : std_logic_vector({w-1} downto 0);
begin
  dut: entity model_lib.masked_reg({architecture})
    generic map (W => {w}, BIAS => {bias}) port map (clk => clk, x => x, y => y);
  process
    file trace : text open write_mode is "raw.trace";
    procedure capture is
      variable row : line;
    begin
      write(row, to_string(y)); writeline(trace, row);
    end procedure;
  begin
    wait for 1 ns; capture;
    {chr(10).join(body)}
    std.env.finish;
  end process;
end architecture;
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wrong-architecture", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="reader-binding-") as dirname:
        temp = Path(dirname)
        host = build_host(temp)
        for w, bias, binary_goals in [(5, 5, [5, 21, 26]), (8, 3, [3, 131, 252])]:
            case = temp / f"w{w}"
            case.mkdir()
            (case / "BoundaryModels.cs").write_text(sources(w))
            def native(role, words):
                job = {"model": f"Boundary.{role}", "sources": ["BoundaryModels.cs"], "values": words}
                (case / f"{role}.json").write_text(json.dumps(job))
                run([DOTNET, str(host / "bin/Lab.dll"), "boundary", str(case), role], case)
                return (case / f"{role}.trace").read_text().splitlines()
            words = [format(value, f"0{w}b") for value in (0, 1 << (w-1), (1 << w)-1)]
            drives = native("Driver", words)
            if drives != words:
                raise ValueError(f"W={w}: native driver changed a word")
            arch = "bypass" if args.wrong_architecture else "rtl"
            (case / "bench.vhd").write_text(testbench(w, bias, drives, arch))
            run([GHDL, "-a", "--std=08", "--work=legacy", str(LAB_DIR / "mask_pkg.vhd")], case)
            run([GHDL, "-a", "--std=08", "--work=model_lib", str(LAB_DIR / "masked_reg.vhd")], case)
            run([GHDL, "-a", "--std=08", "bench.vhd"], case)
            run([GHDL, "-e", "--std=08", "ipbench"], case)
            run([GHDL, "-r", "--std=08", "ipbench", "--assert-level=error"], case)
            raw = (case / "raw.trace").read_text().splitlines()
            expected = ["U" * w] + [format(value, f"0{w}b") for value in binary_goals]
            if raw != expected:
                raise ValueError(f"W={w} raw {raw}, expected {expected}")
            # This experiment admits precisely binary words and uninitialized U bits.
            if any(set(word) - set("U01") for word in raw):
                raise ValueError("Unexpected VHDL symbol")
            observed = native("Observer", [word.replace("U", "X") for word in raw])
            if observed != ["X" * w, *expected[1:]]:
                raise ValueError(f"W={w}: native observation {observed}")
            print(f"W={w}: raw {raw}; native {observed}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from None
