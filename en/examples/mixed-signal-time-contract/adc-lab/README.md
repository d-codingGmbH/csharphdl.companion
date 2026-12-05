# ADC lab: From a loaded input to a switching decision

Why do two different voltages produce the same controller decision? Compare the closed-form step response of an RC input with two ngspice runs. Icarus Verilog simulates the same clocked Schmitt controller on each of the three input sequences. A second experiment moves one edge by a femtosecond.

## Run the experiment

Install Python 3.8 or later, ngspice, and Icarus Verilog. Put `ngspice`, `iverilog` and `vvp` on your command search path. Tested with ngspice 47 and Icarus Verilog 13.0. Open a terminal in this directory.

```sh
python3 run.py --output run
python3 run.py --output early-edge --shift-first
```

The first command must succeed. The second must exit with status 1 and report a difference of −1 fs on the first edge of the coarse run with the same bit value of zero. Output directories must be new. Omitting `--output` discards working data after execution. Use `--ngspice`, `--iverilog` or `--vvp` to specify absolute executable paths. For a relocated Icarus installation, pass its compiler support directory with `--ivl-dir`.

## Circuit and independent reference

The source in `loaded-rc.cir` rises from −0.2 to 1.0 V at 12 and 50 ns and falls back to −0.2 V at 34 and 63 ns. A 50 Ω series resistor feeds the ADC node. A 950 Ω resistor and a 200 pF capacitor connect this node to ground in parallel. The initial DC voltage is −190 mV, and a sustained high level would produce 950 mV. The time constant is 9.5 ns. Samples are taken every 10 ns from 10 through 70 ns.

`reference.csv` contains fixed analytical targets obtained independently of the simulator runs. `step_uv` assumes ideal source steps. During an interval Δt with constant loaded target b and initial voltage v₀, the solution is v = b + (v₀ − b) exp(−Δt/τ). `ramp_uv` gives the closed-form solution for linear source edges with 0.1 ns rise time and 0.2 ns fall time. For a linearly varying loaded target b(t) = b₀ + m t, the response within a segment is v(t) = b₀ + m(t − τ) + (v₀ − b₀ + mτ) exp(−t/τ). Restart t at zero for each segment and use the preceding final voltage as the initial voltage of the next. Both columns use microvolts. `adc8` quantizes the step response rounded to integer microvolts in steps of 4096 µV and saturates to the range 0 to 255. `sense` gives the Schmitt decision. Between 400 and 500 mV the previous state determines the result. The lower threshold clears the bit and the upper threshold sets it.

## Read the results

| Setting | Maximum step | reltol | abstol | vntol | Allowed acquisition error against the ramp reference |
| --- | ---: | ---: | ---: | ---: | ---: |
| coarse | 0.1 ns | 1e-8 | 1e-12 A | 1e-9 V | 40 µV |
| fine | 0.05 ns | 1e-10 | 1e-14 A | 1e-11 V | 15 µV |

1. `run.py` calculates the ideal step response and eight-bit code. It checks both against the reference table, generates the two netlists and runs ngspice. Open `run/fine/voltage.dat`. The two columns are solver time in seconds and node voltage in volts.
2. In `run/fine/acquisitions.csv`, each acquisition lists both neighboring original samples, the interpolated voltage and two absolute differences. At 40 ns the difference from the step model is about 6.11 mV. Every sample must meet the 7 mV bound. The error against the **ramp reference** is much smaller. In the example fine run its maximum was about 0.63 µV. A different internal time grid can change the last digits.
3. `controller.sv` clamps the rounded microvolt inputs to 0 through 750000. Its Schmitt register produces the seven decisions, and the output register captures the preceding decision. Read the `EDGE` lines in `run/sampled/edges.log`, `run/coarse/edges.log` and `run/fine/edges.log`. The columns contain edge number, relative time in whole femtoseconds, SENSE and CONTROL after the registers update. Read SENSE at edges 1 through 7 and CONTROL at edges 2 through 8. Both give `0010010`. The eighth edge exposes the final output.
4. For absolute time comparisons the program adds the integer origin 9007199247240999 fs. The first sample is due at 9007199257240999 fs. In `early-edge/coarse/edges.log` the simulator actually produces the first edge at 9999999 instead of 10000000 relative femtoseconds. The following edge returns to the original schedule. Comparing bit strings alone would miss this failure.

This experiment runs the netlist and controller directly and computes the step response in Python. The C# HDL comparison discussed in the chapter also runs the native sampled ADC with its registered eight-bit output.
