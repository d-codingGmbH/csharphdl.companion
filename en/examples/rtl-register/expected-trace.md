# EX-007 · Expected trace for the modulo-6 counter

The state is a three-bit unsigned pattern. The ordinary count values are 0 through 5. Reset and enable are binary and stable at each rising edge. Reset is synchronous, active high, and takes highest priority. With reset low, the invalid binary states 6 and 7 return to 0 regardless of enable. For counts 0 through 5, enable low holds the current value. Enable high advances the count, with 5 wrapping to 0. The expected trace covers binary inputs at settled observation points. The pseudocode describes this contract and `Hardware.cs` contains the C# HDL counter.

With counting enabled, a complete cycle is 0 → 1 → 2 → 3 → 4 → 5 → 0. Hold and reset modify the sequence according to their priorities. Start at 4 before edge 1 to obtain the following independent trace.

| Edge | Old state | reset | enable | Next state | Reason |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | 100 (4) | 0 | 1 | 101 (5) | Count |
| 2 | 101 (5) | 0 | 1 | 000 (0) | Modulo-6 wrap |
| 3 | 000 (0) | 0 | 0 | 000 (0) | Hold |
| 4 | 000 (0) | 0 | 1 | 001 (1) | Count |
| 5 | 001 (1) | 1 | 1 | 000 (0) | Reset takes priority over enable |

Check these additional boundary cases separately: `count=110, reset=0, enable=0` → `000`, `count=111, reset=0, enable=1` → `000`, and `count=101, reset=0, enable=0` → `101`. Edge 5 distinguishes the fault that gives enable priority over reset. That fault produces `010` where `000` is required.

The values follow from the counter rules. A simulation record should identify the source and tool version, initial state, stimulus, stimulus timing, observation phase and observed values. The trace leaves X/Z and inputs changing at the clock edge, including reset, unspecified. A reset value of 0 makes no claim about physical power-up behavior.

`python3 check.py` compares a separate Python reference model with explicit expectations for all 32 binary combinations of state, reset and enable. `python3 check.py --inject-fault` deliberately reverses reset and enable priority and must report the error with exit code 1. This host check is independent of the native C# HDL test, synthesis and timing analysis.
