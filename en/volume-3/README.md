# Volume 3 · Comparing designs

Which change will speed up the LP-03 four-channel filter without losing a sample? Start with the schedule. Compare how the circuits behave before comparing what it costs to implement them.

Keep the entire `en/` folder. It includes the [LP-02 RV32I core](../examples/rv32i-core/README.md) and the [two-clock experiments](../clock-domains/README.md). Run the commands on this page from `en/volume-3/`. On Windows you can use `py -3` in place of `python3`.

## A five-minute experiment

All you need is Python 3.10 or later and its standard library. First predict when the first value will arrive through a transparent buffer and through a register.

```sh
python3 check.py EX-157
python3 check.py LP-03
python3 check.py --verify
```

Without stalls the transparent buffer delivers the first value at edge 0 and the register at edge 1. In LP-03 four channels take turns. Use [fir_burst.py](optimization/fir_burst.py) to follow the delay of each result in a burst. Supplying an ID prints the output of the corresponding programs. Omit the ID to run each Python experiment once. The `--verify` option first compares the original files against [SHA256SUMS](SHA256SUMS). Leave it off when testing your own edits.

## Run the hardware

Open [Volume-3.slnx](../Volume-3.slnx) or use the command line. The solution uses .NET SDK 10.0.403 and restores the Community 1.2.0 packages from NuGet. The [two stereo projects](stereo/README.md) have their own feed for the bundled source package and their own lock files. Run the four commands on that page in each project separately.

```sh
dotnet restore ../Volume-3.slnx
dotnet build ../Volume-3.slnx --no-restore
dotnet run --no-build --project circuits/FirF
dotnet run --no-build --project circuits/FirSplit -- --export .work/split
python3 core/core.py --exchange .work/kernel
```

FirF reports 226 checked states and FirSplit reports 272. The [shared testbench](circuits/Program.cs) applies the input bits in `cases.json.gz` and compares every output. Each row represents one observation. For a negative test, decompress the vectors into a separate file, flip an output bit and pass the JSON file as the only argument after `--`. The testbench must identify the mismatched row.

Use a new folder for each export. It will contain Verilog, VHDL and an interface description in `export.json`. The last command creates four exchange archives for LP-02 and variants A, B and C. In EX-156-W7 seven cycles separate request and acceptance. For C these are edges 30 and 37. The program leaves the Volume 2 sources intact. Add `--baseline` to export EX-128 with two wait cycles instead. The [model comparisons](core/options.json) are recorded Professional analysis results. For C, the second slot saves zero cycles with a short fetch and 14 with a long fetch.

## Interpreting the numbers

- **Analytical models.** EX-156 takes clock frequencies and an area budget as inputs. With 600 LUTs only P qualifies. At 640 LUTs Q wins on worst-case time. EX-172 models an extra pulse with a 20 fF load. Edit the assumptions in each Python program to test a different case.
- **Board measurements.** Run `python3 optimization/board.py` to analyze [two filter captures](optimization/arty/monitor/) and [two enable captures](optimization/arty/enable/) from the Arty A7-100T. Power is estimated from separate current and voltage averages over the same window. Check the control windows before expressing the difference per useful byte.
- **Timing and area.** [routing.py](optimization/routing.py) processes twelve recorded implementations. For EX-219 and EX-220, [dse_run.py](optimization/dse_run.py) checks all eight generated circuits and their vectors against [exploration.json](optimization/exploration.json). At 70 MHz with three seeds, R, PS, RS and PRS form the Pareto frontier.
- **Archive system.** The [bus traces](optimization/traces/) cover a single 576-byte job. Software takes 52,480 ns and the DMA design takes 10,080 ns. Run `python3 check.py EX-222-D2` to also check stored RTL data for 27 blocks, five fault cases and 18 implementations, plus the phase tables. See [station.sv](archive-system/station.sv) for the wiring. The [clock experiment](../clock-domains/README.md) explains how to regenerate the 120 exchange archives independently.

## Run a fresh design space exploration

The first command evaluates the book data. For the second you also need the .NET SDK and OSS CAD Suite with Icarus Verilog, GHDL, Yosys and nextpnr-ecp5. Replace `OSS_CAD_SUITE` with the installation directory containing `bin/`. Choose a new output directory.

```sh
python3 optimization/dse_run.py
python3 optimization/dse_run.py --suite OSS_CAD_SUITE --out .work/fft
```

Each of the eight designs goes through 812 states in native simulation and in both HDL simulators. Synthesis follows, then three place-and-route runs per design. Compare your new `.work/fft/exploration.json` with the supplied results. Tool versions can affect placement. The numbers describe the ECP5 circuit under test with its boundary registers.

## Find an experiment by book ID

Some sections share a model. Follow the Python links to the source files and start each program in its own folder, or pass the ID to `python3 check.py`. The [complete index](../EXAMPLES.md) includes the first two volumes. See the [license terms](../LICENSE.md) for code, data and text.

| ID | Section and topic | Python | C# HDL and projects |
| --- | --- | --- | --- |
| EX-147 | 3.1.1 · Measurement window for a prefix sum | [core](core/core.py) | – |
| EX-148 | 3.2.1 · Dependencies between load, add and branch | [core](core/core.py) | – |
| EX-149 | 3.3.1 · Scheduling with and without forwarding | [pipeline](core/pipeline.py) | – |
| EX-150 | 3.4.1 · Port contention and memory waits | [pipeline](core/pipeline.py) | – |
| EX-151 | 3.5.1 · Stage boundaries and branch resolution | [pipeline](core/pipeline.py) | – |
| EX-152 | 3.6.1 · From fetch straight to execution | [serial](core/serial.py) | [Exchange](core/Exchange.csproj) |
| EX-153 | 3.6.2 · From data transfer straight to commit | [serial](core/serial.py) | [Exchange](core/Exchange.csproj) |
| EX-154 | 3.7.1 · Forecast for the combined design | [serial](core/serial.py) | [Exchange](core/Exchange.csproj) |
| EX-155 | 3.8.1 · Two sources sharing a memory port | [port](core/port.py), [fair_share](optimization/fair_share.py) | [Exchange](core/Exchange.csproj), [Operands](../clock-domains/Operands/Hardware.cs) |
| EX-156 | 3.9.1 · Comparing candidates under an area limit | [core](core/core.py), [limits](optimization/limits.py), [routing](optimization/routing.py) | [Exchange](core/Exchange.csproj) |
| EX-157 | 3.10.1 · A transparent buffer | [flow](optimization/flow.py), [buffer_trace](optimization/buffer_trace.py) | [Bypass](circuits/Bypass/Bypass.cs), [Registered](circuits/Registered/Registered.cs) |
| EX-158 | 3.10.2 · Getting ahead of a late decision | [flow](optimization/flow.py) | – |
| EX-159 | 3.11.1 · From a single job to a steady stream | [flow](optimization/flow.py) | – |
| EX-160 | 3.11.2 · Three running sums | [flow](optimization/flow.py) | – |
| EX-161 | 3.12.1 · Moving a register across an operation | [flow](optimization/flow.py) | – |
| EX-162 | 3.12.2 · Two frequencies for the same interface | [flow](optimization/flow.py), [timing_edges](optimization/timing_edges.py) | – |
| EX-163 | 3.13.1 · Two products from one multiplier | [area](optimization/area.py) | [Shared](circuits/Shared/Shared.cs), [Parallel](circuits/Parallel/Parallel.cs) |
| EX-164 | 3.13.2 · The cost of input selection | [area](optimization/area.py) | [Shared](circuits/Shared/Shared.cs), [Parallel](circuits/Parallel/Parallel.cs) |
| EX-165 | 3.14.1 · Subtracting a zero point and applying gain | [area](optimization/area.py) | – |
| EX-166 | 3.14.2 · Justifying a narrower path | [area](optimization/area.py) | – |
| EX-167 | 3.15.1 · Distributing three accesses across four banks | [area](optimization/area.py), [ram](optimization/ram.py) | [TableDeep](circuits/TableDeep/TableDeep.cs), [TableEight](circuits/TableEight/TableEight.cs) |
| EX-168 | 3.15.2 · The full circular buffer | [area](optimization/area.py), [ram](optimization/ram.py) | [TableForward](circuits/TableForward/TableForward.cs), [ClearEight](circuits/ClearEight/ClearEight.cs) |
| EX-169 | 3.16.1 · Four phases and three encodings | [area](optimization/area.py) | – |
| EX-170 | 3.16.2 · When two phases appear active together | [area](optimization/area.py) | – |
| EX-171 | 3.17.1 · Counting bit transitions in the controller | [activity](optimization/activity.py), [board](optimization/board.py) | – |
| EX-172 | 3.17.2 · How much does a short pulse cost? | [pulse](optimization/pulse.py) | – |
| EX-173 | 3.18.1 · A register with room for exactly one result | [enable_activity](optimization/enable_activity.py) | – |
| EX-174 | 3.18.2 · Quieting the input to the arithmetic unit | [activity](optimization/activity.py), [enable_activity](optimization/enable_activity.py), [board](optimization/board.py) | – |
| EX-175 | 3.19.1 · Summarizing an activity trace | [activity](optimization/activity.py), [board](optimization/board.py) | – |
| EX-176 | 3.19.2 · Finish early and return to idle | [activity](optimization/activity.py), [fair_energy](optimization/fair_energy.py) | – |
| EX-177 | 3.20.1 · Four independent sample streams | [signal_path](optimization/signal_path.py), [polyphase](optimization/polyphase.py) | [QuarterGate](circuits/QuarterGate/QuarterGate.cs), [FirF](circuits/FirF/FirF.cs) |
| EX-178 | 3.20.2 · Eight architectures for sixteen weights | [signal_path](optimization/signal_path.py), [polyphase](optimization/polyphase.py), [alias_lab](optimization/alias_lab.py), [fir_vectors](optimization/fir_vectors.py), [fir_burst](optimization/fir_burst.py), [split](optimization/split.py) | [FirA](circuits/FirA/FirA.cs), [FirD](circuits/FirD/FirD.cs), [FirF](circuits/FirF/FirF.cs), [FirSplit](circuits/FirSplit/FirSplit.cs) |
| LP-03 | 3.20.1 · Four channels sharing a filter | [signal_path](optimization/signal_path.py), [polyphase](optimization/polyphase.py), [alias_lab](optimization/alias_lab.py), [fir_vectors](optimization/fir_vectors.py), [fir_burst](optimization/fir_burst.py), [split](optimization/split.py) | [FirA](circuits/FirA/FirA.cs), [FirD](circuits/FirD/FirD.cs), [FirF](circuits/FirF/FirF.cs), [FirSplit](circuits/FirSplit/FirSplit.cs), [QuarterGate](circuits/QuarterGate/QuarterGate.cs) |
| EX-179 | 3.21.1 · One quotient bit per step | [signal_path](optimization/signal_path.py) | – |
| EX-180 | 3.21.2 · Angles from shifts and additions | [angles](optimization/angles.py) | – |
| EX-181 | 3.22.1 · A window crosses the image | [signal_path](optimization/signal_path.py) | – |
| EX-182 | 3.22.2 · Two pixels in the same histogram bin | [signal_path](optimization/signal_path.py) | – |
| EX-183 | 3.23.1 · A matrix travels through four cells | [signal_path](optimization/signal_path.py) | – |
| EX-184 | 3.23.2 · Four frequency bins without general multiplication | [signal_path](optimization/signal_path.py) | – |
| EX-185 | 3.24.1 · Time to the next register | [timing_edges](optimization/timing_edges.py), [routing](optimization/routing.py) | [HalfCut](circuits/HalfCut/HalfCut.cs) |
| EX-186 | 3.24.2 · Twelve paths through the same FPGA type | [routing](optimization/routing.py) | – |
| EX-187 | 3.25.1 · Locating a long routing segment | [routing](optimization/routing.py) | – |
| EX-188 | 3.25.2 · One enable for two distant groups | [floorplan](optimization/floorplan.py) | – |
| EX-189 | 3.26.1 · How much does a good seed tell us? | [routing](optimization/routing.py), [floorplan](optimization/floorplan.py) | – |
| EX-190 | 3.26.2 · A synchronous link across the board | [timing_edges](optimization/timing_edges.py) | – |
| EX-191 | 3.27.1 · A correction value belongs to the transaction | [offset](optimization/offset.py) | – |
| EX-192 | 3.27.2 · Substituting a second implementation | [offset](optimization/offset.py) | – |
| EX-193 | 3.28.1 · The magnitude of the minimum value | [family](optimization/family.py) | [Magnitude](circuits/Magnitude/Magnitude.cs) |
| EX-194 | 3.28.2 · How many lanes fit the budget? | [family](optimization/family.py) | – |
| EX-195 | 3.29.1 · One checker for two buffers | [family](optimization/family.py), [fifo_proof](optimization/fifo_proof.py) | [Bypass](circuits/Bypass/Bypass.cs), [Registered](circuits/Registered/Registered.cs) |
| EX-196 | 3.29.2 · A fault hidden by equal data | [family](optimization/family.py), [fifo_proof](optimization/fifo_proof.py), [fair_share](optimization/fair_share.py) | – |
| EX-197 | 3.30.1 · An unfamiliar client | [probe](stereo/stereo-8/probe.py), [family](optimization/family.py) | [Stereo 8/16](stereo/README.md) |
| EX-198 | 3.30.2 · Two timing budgets for the same function | [family](optimization/family.py), [timing_edges](optimization/timing_edges.py) | – |
| EX-199 | 3.31.1 · Two ways to divide a datapath | [pipeline](optimization/pipeline.py), [pipe_lab](optimization/pipe_lab.py) | [PipeFive](circuits/PipeFive/PipeFive.cs) |
| EX-200 | 3.31.2 · The youngest writer takes priority | [pipeline](optimization/pipeline.py), [pipe_lab](optimization/pipe_lab.py) | [PipeFive](circuits/PipeFive/PipeFive.cs) |
| EX-201 | 3.32.1 · A counter for the loop exit | [pipeline](optimization/pipeline.py), [branch_lab](optimization/branch_lab.py) | – |
| EX-202 | 3.32.2 · A late response after a branch | [pipeline](optimization/pipeline.py), [branch_lab](optimization/branch_lab.py) | – |
| EX-203 | 3.33.1 · A sum of squares on RV32I | [processor](optimization/processor.py) | – |
| EX-204 | 3.33.2 · The cost of an arithmetic unit | [processor](optimization/processor.py) | – |
| EX-205 | 3.34.1 · Two arrays compete for a slot | [processor](optimization/processor.py), [cache_lab](optimization/cache_lab.py), [cache_archive](optimization/cache_archive.py) | [CacheControl](circuits/CacheControl/CacheControl.cs) |
| EX-206 | 3.34.2 · Reading one line ahead | [processor](optimization/processor.py), [cache_lab](optimization/cache_lab.py) | [CacheControl](circuits/CacheControl/CacheControl.cs) |
| EX-207 | 3.35.1 · The cost of an archive block | [transport](optimization/transport.py), [cache_archive](optimization/cache_archive.py) | – |
| EX-208 | 3.35.2 · Handing over a memory buffer | [transport](optimization/transport.py), [dma_owner](optimization/dma_owner.py) | – |
| EX-209 | 3.36.1 · A checksum over the archive block | [transport](optimization/transport.py) | – |
| EX-210 | 3.36.2 · A reserve for the audio clock | [transport](optimization/transport.py) | – |
| EX-211 | 3.37.1 · One block from input to decision | [station](optimization/station.py) | [FirF](circuits/FirF/FirF.cs) |
| EX-212 | 3.37.2 · Two jobs for the same station | [station](optimization/station.py), [fair_share](optimization/fair_share.py) | – |
| EX-213 | 3.38.1 · A filter as a design space | [design_space](optimization/design_space.py) | – |
| EX-214 | 3.38.2 · From parameter to trial | [design_space](optimization/design_space.py), [trial_grid](optimization/trial_grid.py) | – |
| EX-215 | 3.39.1 · Finding the Pareto frontier | [pareto](optimization/pareto.py) | – |
| EX-216 | 3.39.2 · When the objective changes | [pareto](optimization/pareto.py), [budget_search](optimization/budget_search.py) | – |
| EX-217 | 3.40.1 · From time window to frequency bins | [fft64](optimization/fft64.py), [spectrum_lab](optimization/spectrum_lab.py) | – |
| EX-218 | 3.40.2 · A butterfly with complex rotation | [fft64](optimization/fft64.py), [fft_memory](optimization/fft_memory.py) | [Butterfly](circuits/Butterfly/Butterfly.cs) |
| EX-219 | 3.41.1 · Eight butterfly variants | [dse_run](optimization/dse_run.py) | [TrialO](circuits/TrialO/TrialO.cs), [TrialP](circuits/TrialP/TrialP.cs), [TrialR](circuits/TrialR/TrialR.cs), [TrialS](circuits/TrialS/TrialS.cs), [TrialPR](circuits/TrialPR/TrialPR.cs), [TrialPS](circuits/TrialPS/TrialPS.cs), [TrialRS](circuits/TrialRS/TrialRS.cs), [TrialPRS](circuits/TrialPRS/TrialPRS.cs) |
| EX-220 | 3.41.2 · Reusing a result | [dse_run](optimization/dse_run.py) | – |
| EX-221 | 3.42.1 · Can the teaching core copy the data? | [archive_system](optimization/archive_system.py), [station](optimization/station.py) | [FirF](circuits/FirF/FirF.cs) |
| EX-222 | 3.42.2 · When can the DMA release the bank? | [archive_system](optimization/archive_system.py), [dma_owner](optimization/dma_owner.py), [audit](archive-system/audit.py), [phases](../clock-domains/phases.py) | [ArchiveDma](circuits/ArchiveDma/ArchiveDma.cs), [Transfer](../clock-domains/README.md) |
| EX-156-W7 | 3.9.1 · Seven wait cycles at the store | [core](core/core.py), [limits](optimization/limits.py), [routing](optimization/routing.py) | [Exchange](core/Exchange.csproj) |
| EX-222-D2 | 3.42.2 · Three blocks in two clock domains | [archive_system](optimization/archive_system.py), [dma_owner](optimization/dma_owner.py), [audit](archive-system/audit.py), [phases](../clock-domains/phases.py) | [ArchiveDma](circuits/ArchiveDma/ArchiveDma.cs), [Transfer](../clock-domains/README.md) |
