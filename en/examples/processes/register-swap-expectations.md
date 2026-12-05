# EX-005 · Expected values for a register swap

The active clock edge is rising. Reset is synchronous, active high, and takes priority over enable. All inputs are binary and stable at the edges under consideration. At an active edge, both right-hand sides use the old state. Both new register values become visible together. The table follows directly from these rules. To reproduce it with the C# HDL implementation in `Hardware.cs`, specify the initial state, when the inputs are driven, and the settled phase at which the state is sampled.

| Edge | State before `(a,b)` | reset | enable | State after `(a,b)` | Reason |
| --- | --- | --- | --- | --- | --- |
| 1 | (0,1) | 0 | 1 | (1,0) | Both new values come from the old state |
| 2 | (1,0) | 0 | 0 | (1,0) | Hold |
| 3 | (1,0) | 1 | 1 | (0,0) | Reset takes priority |
| 4 | (0,0) | 0 | 1 | (0,0) | Swap equal values |

Consider a faulty implementation in which each assignment is visible immediately. In the first row, `a := b; b := a` would produce `(1,1)`. The correct result is `(1,0)`. A test that starts with equal bits, or observes only the reset state, can miss this error. The table assumes a settled observation after each update. It gives no expected result for reset changing at the clock edge or for nonbinary values. The hand calculation is independent of the simulator and of any synthesis result.
