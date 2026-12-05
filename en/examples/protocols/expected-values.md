# EX-029 — Ready/valid contract and protocol monitors

EX-029 checks a finite binary host-model trace for the LP-01 single-entry buffer. The file `flow.pseudo` expresses the protocol in pseudocode. The separate Python model in `check.py` uses a scoreboard and assertions. A successful run establishes agreement over the specified host-model steps. Executing the C# HDL model, testing hardware and proving properties for unbounded sequences are separate activities.

## Contract and observation points

The interface uses one clock, a rising active edge, synchronous reset with priority, and binary signals stable before the edge. Before the edge, `out_valid = pending`, `out_data = data` and `in_ready = !pending || out_ready`. `out_data` is meaningful only when `out_valid=1`. A transfer requires `reset=0` and `valid=ready=1` at the same edge. An input word is eight bits wide. The result is its eight-bit complement `in_data XOR FF`. The buffer starts empty for this example. Hardware power-up state is a separate matter.

With `out_ready=0`, a full buffer holds its valid output word stable. The sender also holds an offered input stable until acceptance unless a coordinated reset intervenes. When input and output transfer together, the receiver takes the **old** output word, and the buffer stores the result of the new input. A previously empty buffer cannot pass an accepted input through at that same edge. Reset empties the buffer and aborts its pending entry. Even if `valid` and `ready` are high immediately before the edge, no transfer occurs. Connected components must agree on the handling of reset and discarded outstanding inputs.

The table shows signals and transfer decisions **before** each edge and buffer occupancy **after** it. This ideal state sequence abstracts away simulator regions, setup and hold times, asynchronous reset release and multivalued logic.

## Independent expected trace

Data is hexadecimal. A `--` marks invalid output data. `I` and `O` record actual input and output transfers. A high signal level alone does not count as a transfer.

| Edge | Reset | in_valid / in_data | out_ready | in_ready | out_valid / out_data | I / O | pending after edge |
| ---: | ---: | --- | ---: | ---: | --- | --- | ---: |
| 0 | 1 | 1 / 10 | 1 | 1 | 0 / -- | 0 / 0 | 0 |
| 1 | 0 | 1 / 12 | 0 | 1 | 0 / -- | 1 / 0 | 1 |
| 2 | 0 | 1 / 34 | 0 | 0 | 1 / ED | 0 / 0 | 1 |
| 3 | 0 | 1 / 34 | 0 | 0 | 1 / ED | 0 / 0 | 1 |
| 4 | 0 | 1 / 34 | 0 | 0 | 1 / ED | 0 / 0 | 1 |
| 5 | 0 | 1 / 34 | 1 | 1 | 1 / ED | 1 / 1 | 1 |
| 6 | 0 | 0 / 00 | 0 | 0 | 1 / CB | 0 / 0 | 1 |
| 7 | 1 | 1 / 56 | 1 | 1 | 1 / CB | 0 / 0 | 0 |
| 8 | 0 | 1 / 78 | 1 | 1 | 0 / -- | 1 / 0 | 1 |
| 9 | 0 | 0 / 00 | 1 | 1 | 1 / 87 | 0 / 1 | 0 |

The accepted inputs are `[12, 34, 78]`. The delivered results are `[ED, 87]`. The previously accepted input that produced `CB` is aborted at edge 7. Reset also prevents acceptance of `56` at this edge even though both valid/ready pairs are high. At edge 8, the newly accepted input has yet to reach the output.

## Running the checks and injecting faults

Use Python 3 with assertions enabled. The script explicitly rejects optimized mode (`python3 -O`). From the edition root run:

```sh
python3 examples/protocols/check.py
python3 examples/protocols/check.py --fault stall
python3 examples/protocols/check.py --fault reset
python3 examples/protocols/check.py --fault replacement
```

The normal run prints `PASS: EX-029 trace, monitors and scoreboard; host model only` and exits with code 0. The independent scoreboard queues the expected results of accepted inputs until delivery. Assertions check that the sender holds its stalled input, the buffer holds its stalled output, transfers occur at the correct edges, order and capacity are preserved, and reset empties the buffer and suppresses transfers. The full trace is also compared with the table above. Each option changes the model only in the running process.

| Mutation | Expected first diagnostic | Exit code |
| --- | --- | ---: |
| `stall` | `edge 3: output changed while stalled` | 1 |
| `reset` | `edge 0: transfer during reset` | 1 |
| `replacement` | `edge 5: lost or duplicated transaction` | 1 |

The reset mutation is first detected at edge 0. The correct trace also checks reset at edge 7 with a full buffer and both valid/ready pairs high. The program stops on the first failed assertion. An invalid argument or disabled assertions gives exit code 2.

If `out_ready=0` indefinitely, delivery need never occur. A liveness claim requires an explicit fairness or eventual-readiness assumption and the absence of an intervening reset abort. This finite trace establishes behavior only for the recorded sequence. Claims about fairness, duplication over arbitrary sequences, metastability, timing or physical implementation need evidence at those levels. A concrete EDA check identifies stimulus, observation phases, tool and target profiles, and the checks actually run.
