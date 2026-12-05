# EX-059 · Portable FIFO experiment

This experiment checks a two-entry, eight-bit FIFO described in C# HDL. A Python scoreboard uses a queue to predict port values. Native simulation and the exported designs running in Icarus and GHDL receive the same inputs.

## Run

Install the companion's .NET SDK 10.0.403, Python 3.8 or later, Icarus Verilog including `iverilog` and `vvp`, and GHDL with VHDL-2008 support. Put the executables on your search path or specify them with `--dotnet`, `--iverilog`, `--vvp` and `--ghdl`. The [NuGet restore](../../../README.md) downloads the C# HDL packages for the [companion runner](../../practical-listings/Runner/Runner.csproj). The complete experiment uses all three simulators.

Run these commands from this directory. The script builds the companion runner.

```sh
python3 run.py --output run
python3 run.py --replay run/clean-full/stimulus.json
```

The first command creates a new directory called `run`. The second reads the recorded input values directly. Without `--output`, temporary experiment files are removed at the end of the run. Choose a new directory name for each run you wish to keep.

## What is compared?

[Fifo.cs](Fifo.cs) describes the circuit. [scenario.py](scenario.py) generates eight offers with seed 8705 and models transfers as dequeues and enqueues. The producer holds an offer while stalled. Before and after each rising edge the scoreboard compares ready, valid and, whenever the output is valid, the data word. [benches.py](benches.py) binds ports using the export metadata and generates both external benches. All three routes use values predicted by the scoreboard.

[run.py](run.py) runs five cases. `clean-full` and `clean-reduced` must pass. For the three fault cases the driver flips bit 0 of the output data bus in an in-memory copy of the source and regenerates both exports. `fault-full` reveals the first mismatch. `fault-prefix` keeps only the two edges through that observation. `fault-reduced` also sets the ignored payload on the reset edge to zero. All three must reproduce the same first failure.

| Observation | Expected result for the fault cases |
| --- | --- |
| Logical observation | Edge 1 at 30 fs, Settled |
| Signal | OutData while output is valid |
| Expected / observed | 0x2E / 0x2F |
| Sample time in Icarus and GHDL | 31 fs |

Each retained case contains the concrete input file, native job, Verilog, VHDL, export metadata and both HDL sample logs. The 1 fs offset between rising edge and HDL sample orders events in this RTL experiment. The model uses no physical gate delays. The short case isolates the first data mismatch. The eight-edge sequence also exercises a simultaneous exchange at full occupancy and a subsequent drain to empty.
