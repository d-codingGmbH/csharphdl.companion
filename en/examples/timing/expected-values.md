# EX-018 · Setup and hold on a simplified path

This exercise uses invented timing values for one register-to-register path. `cases.json` supplies the inputs, `calculation.pseudo` gives the calculation rules and `check.py` performs the arithmetic as a separate host check. The numbers are independent of any target profile, static timing analysis report or hardware measurement.

## Reference point and assumptions

All times are in nanoseconds. The active launch edge arrives at the source register at `t=0`. The corresponding active capture edge arrives at the destination register at `t=+0.20 ns`. Thus `skew = capture arrival - launch arrival = +0.20 ns`. Both registers use the same ideal 10 ns clock, with no phase shift or multicycle exception. Setup uses the next capture edge. Hold uses the capture edge corresponding to the launch edge under consideration. Setup and hold uncertainties are separate prescribed margins. The maximum and minimum data path delays each include the relevant combinational and routing delays.

| Common input | Value |
| --- | ---: |
| Clock period | 10.00 ns |
| Capture-minus-launch skew | +0.20 ns |
| Setup uncertainty / hold uncertainty | 0.10 / 0.05 ns |
| Maximum / minimum clock-to-Q delay | 1.00 / 0.30 ns |
| Destination setup time / hold time | 0.30 / 0.20 ns |

Arrival times are measured relative to the launch edge. Positive setup uncertainty reduces the time available. Positive hold uncertainty increases the minimum time required. With `Dmax` and `Dmin` denoting the data path delays, the equations are:

```text
setup arrival  = tCQmax + Dmax
setup required = period + skew - setup uncertainty - setup time
setup slack    = setup required - setup arrival

hold arrival   = tCQmin + Dmin
hold required  = skew + hold uncertainty + hold time
hold slack     = hold arrival - hold required
```

The required time for setup is `10.00 + 0.20 - 0.10 - 0.30 = 9.80 ns`. For hold it is `0.20 + 0.05 + 0.20 = 0.45 ns`. Negative slack indicates a violation of the corresponding condition. Zero or positive slack satisfies it for this particular path and set of assumptions.

## Two hypothetical path variants

| Variant | Dmax / Dmin | Setup arrival / required / slack | Hold arrival / required / slack |
| --- | --- | --- | --- |
| A | 9.00 / 0.50 ns | 10.00 / 9.80 / **−0.20 ns** | 0.80 / 0.45 / **+0.35 ns** |
| B | 7.80 / 0.35 ns | 8.80 / 9.80 / **+1.00 ns** | 0.65 / 0.45 / **+0.20 ns** |

Variant A violates setup and meets hold. In variant B the shorter maximum delay meets setup in this model. Its minimum delay is shorter too. The hold margin falls from 0.35 to 0.20 ns and remains positive with the given numbers. Improving setup can therefore consume hold margin. The figures illustrate a hypothetical design change.

## Host check and scope

This check requires Python 3.9 or later. Run the following from the root of the example collection.

```sh
python3 examples/timing/check.py
python3 examples/timing/check.py --inject-fault
```

The first run computes setup and hold with decimal arithmetic. It compares arrival, required time and slack with the independent expectations above. It reports `setup slack -0.20 ns; hold slack +0.35 ns` for A and `setup slack +1.00 ns; hold slack +0.20 ns` for B. It finishes with `PASS: EX-018 matches independent expected values; host calculation only` and exits with status 0.

The fault case changes the minimum data path delay for B to `0.05 ns` in memory. The hold arrival becomes `0.30 + 0.05 = 0.35 ns`, giving hold slack of `0.35 - 0.45 = -0.10 ns`. The check detects the changed input and results and exits with status 1. The source files stay intact. The test covers this specific fault.

The calculation considers one idealized edge relationship on a single path. Actual timing analysis must account for the applicable clock and I/O constraints, path coverage and exceptions, cell and routing delays, process, voltage and temperature corners, and relevant uncertainties and correlations. Tools may use different reference points and reporting conventions. Check where each uncertainty is already included to avoid counting it twice. A positive slack in this exercise establishes only the corresponding condition under these assumptions. Timing closure and device behavior require implementation evidence.
