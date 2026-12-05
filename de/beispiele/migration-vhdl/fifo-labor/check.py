"""Run from either companion language tree. Set GHDL/DOTNET to select executables."""
import argparse
from collections import deque
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

LAB_DIR = Path(__file__).resolve().parent
GHDL = os.environ.get("GHDL", "ghdl")
DOTNET = os.environ.get("DOTNET", "dotnet")
PORTS = ("Clock", "Reset", "Put", "Take", "Data", "Result", "Count")
EDIT_FROM = "Hw.Drive(stored, Hw.Read(Data));"
EDIT_TO = "Hw.Drive(stored, Hw.Read(Data) ^ Hw.U<W>(1));"


def run(cmd, cwd):
    subprocess.run(cmd, check=True, cwd=cwd)


def binding(w, d):
    width = f"W{w}"
    ports = "\n    ".join(f'[Connect("{p}", nameof({p}))]' for p in PORTS)
    return f"""using CSharpHDL;
namespace Reader;
[BitWidth({w})] public readonly struct {width} : IWidth {{ }}
[MemoryDepth({d})] public readonly struct D{d} : IMemoryDepth {{ }}
[Module]
public class Top {{
    public Input<Logic4> Clock, Reset, Put, Take;
    public Input<Bits<{width}>> Data;
    public Output<Bits<{width}>> Result;
    public Output<Bits<DepthCount<D{d}>>> Count;
    [Instance]
    {ports}
    public Fifo<{width}, D{d}> Queue;
}}
"""


def vectors(w, d, edited):
    queue = deque()
    high = 1 << (w - 1)
    sequence = [(1, 0, 0, 0), (0, 0, 1, 0)]
    sequence.extend((0, 1, 0, high + i) for i in range(d))
    sequence += [(0, 1, 0, 7), (0, 1, 1, 5), (0, 0, 0, 0)]
    sequence.extend((0, 0, 1, 0) for _ in range(d + 1))
    sequence += [(0, 1, 1, 3), (1, 1, 1, 9), (0, 0, 1, 0)]
    rows = []
    for reset, put, take, value in sequence:
        row = dict(Reset=reset, Put=put, Take=take, Data=value)
        if reset:
            queue.clear()
        else:
            if take and queue:
                row["Result"] = queue.popleft()
            if put and len(queue) < d:
                queue.append(value ^ int(edited))
        row["Count"] = len(queue)
        rows.append(row)
    return rows


def bench(w, d, rows, exported=None):
    if exported:
        target = exported["vhdl"]["top"]
        names = {p: exported["ports"][p]["vhdl"] for p in PORTS}
        maps = [f'{names[p]} => {p.lower()}' for p in PORTS]
        maps.append("chdl_observe => open")
        count_type = f'std_ulogic_vector({d.bit_length()-1} downto 0)'
        count_as_int = "to_integer(unsigned(count))"
        data_type = f'std_ulogic_vector({w-1} downto 0)'
        as_bits = "std_ulogic_vector(to_unsigned({}, data'length))"
    else:
        target = f"reader_fifo(rtl) generic map (W => {w}, D => {d})"
        maps = ["clk => clock", "reset => reset", "put => put", "take => take",
                "data => data", "result => result", "count => count"]
        count_type = f'natural range 0 to {d}'
        count_as_int = "count"
        data_type = f'unsigned({w-1} downto 0)'
        as_bits = "to_unsigned({}, data'length)"
    steps = []
    for i, row in enumerate(rows):
        steps.append(" ".join(f"{p.lower()} <= '{row[p]}';" for p in ("Reset", "Put", "Take")))
        steps.extend([f"data <= {as_bits.format(row['Data'])};", "wait for 2 ns;",
                      "clock <= '1'; wait for 2 ns;",
                      f"""assert {count_as_int} = {row['Count']} report "count row {i}" severity failure;"""])
        if "Result" in row:
            steps.append(f"""assert result = {as_bits.format(row['Result'])} report "word row {i}" severity failure;""")
        steps.append("clock <= '0'; wait for 2 ns;")
    return f"""library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity bench is end entity;
architecture sim of bench is
  signal clock, reset, put, take : std_ulogic := '0';
  signal data : {data_type} := (others => '0');
  signal result : {data_type};
  signal count : {count_type};
begin
  dut: entity work.{target} port map ({', '.join(maps)});
  process begin
    {chr(10).join(steps)}
    std.env.finish;
  end process;
end architecture;
"""


def ghdl_bench(work, sources, benchtext):
    work.mkdir(parents=True, exist_ok=True)
    (work / "bench.vhd").write_text(benchtext)
    run([GHDL, "-a", "--std=08", *sources, "bench.vhd"], work)
    run([GHDL, "-e", "--std=08", "bench"], work)
    run([GHDL, "-r", "--std=08", "bench", "--assert-level=error"], work)


def build_host(temp):
    practice = os.environ.get("PRACTICE_ROOT")
    if not practice:
        practice = next((p for p in (LAB_DIR.parents[1] / "praxis-listings",
                                     LAB_DIR.parents[1] / "practical-listings") if p.is_dir()), None)
    if not practice or not (Path(practice) / "Runner/Design.cs").is_file():
        raise SystemExit("Cannot find the practical-listings test driver.")
    host = temp / "host"
    run([DOTNET, "build", str(LAB_DIR / "Lab.csproj"), "-o", str(host / "bin"),
         f"-p:Practice={Path(practice).resolve()}"], LAB_DIR)
    return host


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--negative", action="store_true", help="use original expected data for an edited DUT")
    parser.add_argument("--ghdl-only", action="store_true", help="check the original VHDL only")
    args = parser.parse_args()
    if args.negative and args.ghdl_only:
        parser.error("--negative exercises the edited C# module")
    with tempfile.TemporaryDirectory(prefix="reader-fifo-") as dirname:
        temp = Path(dirname)
        if not args.ghdl_only:
            host = build_host(temp)
        for w in (5, 8):
            for d in (2, 4):
                base = temp / f"w{w}d{d}"
                original = vectors(w, d, False)
                ghdl_bench(base / "original", [str(LAB_DIR / "fifo.vhd")], bench(w, d, original))
                if args.ghdl_only:
                    continue
                for edited in (False, True):
                    work = base / ("edited" if edited else "clean")
                    work.mkdir()
                    source = (LAB_DIR / "Fifo.cs").read_text()
                    if edited:
                        if source.count(EDIT_FROM) != 1:
                            raise ValueError("Expected one write-data edit point")
                        source = source.replace(EDIT_FROM, EDIT_TO)
                    (work / "Fifo.cs").write_text(source)
                    (work / "Top.cs").write_text(binding(w, d))
                    rows = vectors(w, d, edited and not args.negative)
                    (work / "job.json").write_text(json.dumps({"model": "Reader.Top", "sources": ["Fifo.cs", "Top.cs"], "rows": rows}))
                    run([DOTNET, str(host / "bin/Lab.dll"), str(work)], host)
                    info = json.loads((work / "export/export.json").read_text())
                    sources = [str(work / "export/vhdl" / f["path"]) for f in info["vhdl"]["files"]]
                    sources.sort(key=lambda name: {"chdl_rules.vhd": 0, "chdl_m15_rules.vhd": 1}.get(Path(name).name, 2))
                    ghdl_bench(work / "ghdl", sources, bench(w, d, rows, info))
                print(f"PASS W={w} D={d}", flush=True)
        print("PASS original VHDL" if args.ghdl_only else "PASS original VHDL, native and exported VHDL")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from None
