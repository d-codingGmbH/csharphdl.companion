# EX-031 — An end-to-end digital teaching system

EX-031 extends the LP-01 contract with a queue for two result words. The single-entry LP-01 stage retains its own contract. This example uses a binary Python host model with two circular-buffer slots, an independently maintained reference queue and a hand-derived expected trace to check one finite sequence. The file `system.pseudo` expresses the design in pseudocode. The optional analog input and second clock identify a **planned boundary** outside the simulated system. EX-030 illustrates an ideal converter separately.

## System contract

The system accepts eight-bit words on `in_valid/in_ready/in_data`, inverts the eight bits using XOR `FF` and presents results in acceptance order on `out_valid/out_ready/out_data`. Both ports and both storage slots use one rising clock edge. Binary signal values are stable before the edge. For this trace the buffer starts empty. A physical implementation needs its own initialization contract.

Before an edge, `out_valid = (count > 0)`. The oldest entry is meaningful only while the output is valid. The rule `in_ready = (count < 2) OR out_ready` lets a full buffer accept a new input when its old head transfers out on the same edge. A transfer requires `reset=0` and both `valid` and `ready` asserted. Transfer decisions use values **before** the edge. The table gives state and buffer contents **after** it. An empty buffer has no combinational fall-through. During an output stall, `out_valid` and the oldest word remain stable. The sender holds a valid, unaccepted input until acceptance unless a coordinated reset aborts it.

Synchronous active-high reset takes priority, suppresses both transfer counts and discards all pending results. Connected components must agree on how to handle these aborts. This contract specifies neither asynchronous reset nor its physical release behavior.

## Hand-derived expected trace

All data is hexadecimal. A `--` marks invalid output data. The buffer contents are listed in delivery order after the edge. `I/O` indicates which input and output transfers actually count.

| Edge | reset | in_valid / in_data | out_ready | in_ready | out_valid / out_data | I / O | Buffer after edge |
| ---: | ---: | --- | ---: | ---: | --- | --- | --- |
| 0 | 1 | 1 / 10 | 1 | 1 | 0 / -- | 0 / 0 | [] |
| 1 | 0 | 1 / 12 | 0 | 1 | 0 / -- | 1 / 0 | [ED] |
| 2 | 0 | 1 / 34 | 0 | 1 | 1 / ED | 1 / 0 | [ED, CB] |
| 3 | 0 | 1 / 56 | 0 | 0 | 1 / ED | 0 / 0 | [ED, CB] |
| 4 | 0 | 1 / 56 | 0 | 0 | 1 / ED | 0 / 0 | [ED, CB] |
| 5 | 0 | 1 / 56 | 1 | 1 | 1 / ED | 1 / 1 | [CB, A9] |
| 6 | 0 | 1 / 78 | 1 | 1 | 1 / CB | 1 / 1 | [A9, 87] |
| 7 | 1 | 1 / 9A | 1 | 1 | 1 / A9 | 0 / 0 | [] |
| 8 | 0 | 1 / A5 | 1 | 1 | 0 / -- | 1 / 0 | [5A] |
| 9 | 0 | 0 / 00 | 1 | 1 | 1 / 5A | 0 / 1 | [] |

The accepted inputs are `[12, 34, 56, 78, A5]`. The receiver takes `[ED, CB, 5A]` and reset aborts `[A9, 87]`. At edge 7 both valid/ready pairs are high but reset suppresses both transfers. At edge 8 the empty output shows that a newly accepted input has no fall-through path.

The host model uses two slots and a circular pointer. The scoreboard maintains a separate FIFO list of expected results. It checks stalled words, transfer decisions, order, occupancy, aborts and the expected trace. This finite sequence covers only its specified inputs. Progress requires a receiver that is ready sufficiently often and an agreed policy for reset aborts. Keeping `out_ready=0` indefinitely prevents delivery.

## Illustrative timing case and planned EDA flow

For **one hypothetical** register-to-register path, assume an 8 ns budget, 1 ns clock-to-Q delay, 5 ns data-path delay and 1 ns setup time. The total is 7 ns, giving slack of 8−7 = **+1 ns**. The calculation assumes zero clock skew and uncertainty. It omits hold constraints, other paths, the clock distribution network and operating corners. The host check computes exactly in picoseconds and compares `(7000, 1000)` as `(total, slack)` with the expected values. The assumed delays are teaching inputs. They were neither measured nor obtained from a hardware library, tool report or model execution. A physical timing sign-off requires a constrained implementation.

For a concrete system, plan the following steps separately and retain the evidence from each completed step.

1. Record versions of the specification and reset, interface, memory and environment contracts. A source in another clock domain or an analog source also needs a handoff and CDC/RDC contract.
2. Identify the parameters, stimulus, observation phases and expectations for the executable C# HDL design and its testbench. Simulate backpressure, reset and simultaneous replacement.
3. Export and synthesize for a defined target with known tool versions, cell or memory libraries and constraints. Review warnings, memory mapping, resource use and preserved structure.
4. Run static timing analysis for relevant setup and hold paths and operating modes. Include clock uncertainty and all constraints with justified exceptions. Follow with placement, physical checks and target-specific tests as applicable.
5. For a clock-domain or analog boundary, select suitable models, perform structural CDC/RDC analysis and qualify the physical implementation. The EX-031 host model contains no such crossing.

The Python run and arithmetic exercise do not execute this EDA flow. HDL, export, synthesis, measured timing, physical implementation, analog behavior and hardware operation each need their own results.

## Running the example and its fault cases

Python 3 and the standard library are sufficient. Run from the edition root.

```sh
python3 examples/complete-system/check.py
python3 examples/complete-system/check.py --fault stall
python3 examples/complete-system/check.py --fault reset
python3 examples/complete-system/check.py --fault replacement
python3 examples/complete-system/check.py --fault timing
```

The normal run prints `PASS: EX-031 bounded host system and illustrative arithmetic; host model only` and exits with code 0. The `stall` mutation overwrites the stalled head and is detected at edge 3. The `reset` mutation ignores reset and is detected at edge 0. The `replacement` mutation loses the new input when replacing an entry in a full buffer and is detected at edge 5. The `timing` mutation increases the assumed data-path delay to 7 ns, giving a total of 9 ns and slack of −1 ns. These values disagree with the expected result. All four fault runs exit with code 1. Invalid options give exit code 2. Each mutation affects only the running process.
