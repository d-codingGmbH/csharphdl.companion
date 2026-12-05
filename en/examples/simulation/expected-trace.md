# EX-010 · A scheduling convention for tracing a clock edge

This exercise uses an explicit convention for tracing the pseudocode by hand. Start with binary state `a`, `b`, `y` equal to `0,0,0` and the combinational function `y = a XOR b`. At each rising edge the register updates are `a'=1` and `b'=old a`. Delta 0 shows the old values. At delta 1 both registers have updated together while `y` still holds its old value. Delta 2 shows the updated `y`. These delta numbers belong to the exercise. When testing the accompanying C# HDL implementation, use the phases defined by its simulator.

| Time | Delta | a | b | y | Meaning |
| ---: | ---: | ---: | ---: | ---: | --- |
| 10 | 0 | 0 | 0 | 0 | Before the register update |
| 10 | 1 | 1 | 0 | 0 | New registers, old output |
| 10 | 2 | 1 | 0 | 1 | Combinational output settled |
| 20 | 0 | 1 | 0 | 1 | Before the register update |
| 20 | 1 | 1 | 1 | 1 | New registers, old output |
| 20 | 2 | 1 | 1 | 0 | Combinational output settled |

The expected values follow by hand from the rules above. Sampling at time 10, delta 1 gives `y=0`. The settled value at delta 2 is `y=1`. Run `python3 check.py` to check a separate Python host model against the table. `python3 check.py --inject-fault` samples too early and must detect the mismatch with exit code 1. The Python check exercises its own scheduler. Initialization, time resolution, multiple drivers, multivalued logic and observation points for a hardware run must follow the semantics of the simulator under test.
