# C# HDL – Examples for Volumes 1–3

[Volume 3 and the LP-03 four-channel filter](volume-3/README.md) · [Solution](Volume-3.slnx) · [Two clock domains](clock-domains/README.md)

[Additional experiments on data paths, memory and system timing](lab/README.md)

Look up the ID printed in the book in the [example index](EXAMPLES.md). It leads to source files, inputs and expected results. LP-01 is the measurement station. LP-02 is the RV32I core with its bus, traps and connection to the station.

## Getting started with Volumes 1 and 2

Open this folder in VS Code or open [CSharpHDL.slnx](CSharpHDL.slnx) in Visual Studio 2026. You need .NET SDK 10.0.403 and Python 3.10 or later. On Windows you can use `py -3` in place of `python3`. Run these commands from the `en/` folder.

NuGet restores the Community Edition 1.0.1 packages and their dependencies. The [central package versions](examples/Directory.Packages.props) apply to the entire solution. The default source is [nuget.org](https://www.nuget.org/). The publisher lists its alternative feed on the [publisher’s website](https://www.d-coding.de/).

Hardware examples use expressions such as `q + Hw.U<W3>(1)` for `Hw.Add(q, Hw.U<W3>(1))`. For subtraction, `a - b` and `Hw.Subtract(a, b)` describe the same operation. [EX-040](examples/values-and-widths/Hardware.cs) shows a four-bit difference alongside the result of widening the same inputs to five bits before subtracting. The operators `&`, `|`, `^` and `~` express bitwise gates. Reads and writes remain explicit with `Hw.Read`, `Hw.Q`, `Hw.Drive` and `Hw.Next`. Inside hardware `for` loops, use the named methods because the compiler validates the loop body before unrolling it. The [Community package sources](https://github.com/d-codingGmbH/csharphdl.community) are available under Apache-2.0.

```sh
dotnet restore CSharpHDL.slnx
dotnet build CSharpHDL.slnx --no-restore
python3 examples/ide-workspace/run.py --action all
```

In the `Counter` project, open the linked [Hardware.cs](examples/rtl-register/Hardware.cs) source. The counter reads `0, 1, 2, 2, 3, 4, 5, 0, 0, 1` after ten rising edges. The lab checks 21 values, detects a deliberate early wrap and writes Verilog and VHDL output under `examples/ide-workspace/.work/`.

## Learning paths

| Book example | Command from this folder |
| --- | --- |
| EX-001, register swap | `dotnet run --project examples/register-swap/RegisterSwap.csproj` |
| EX-007, counter | `python3 examples/csharp-hdl/check.py --id EX-007` |
| LP-01, measurement station | `python3 examples/csharp-hdl/check.py --id LP-01` |
| LP-02, book program | `python3 examples/rv32i-core/check.py --case book-program` |
| LP-02, program suite and fault cases | `python3 examples/rv32i-core/check.py --controls` |
| LP-02, HDL simulation and synthesis | `python3 examples/rv32i-eda/check.py --tool-root OSS_CAD_SUITE` |

For the EDA examples, replace `OSS_CAD_SUITE` with the extracted 2026-11-01 OSS CAD Suite directory. Individual example folders document the commands for their models. Files ending in `.pseudo` describe the design contracts used in the book.

[Licensing and attribution](LICENSE.md)

## Further experiments in Volumes 1 and 2

- [Fixed issue spacing and reset](examples/rtl-pipeline-design/schedule-lab/README.md)
- [Exchange a clock and reset boundary](examples/cdc-rdc/clock-domain-lab/README.md)
- [Replay one FIFO trace in three simulators](examples/testbench-reproducibility/replay-lab/README.md)
- [Check a FIFO family and a typed VHDL boundary](examples/migration-vhdl/fifo-lab/README.md)
- [Compare the electrical ADC input and controller decision](examples/mixed-signal-time-contract/adc-lab/README.md)
