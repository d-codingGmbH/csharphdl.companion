# EX-012 — Properties and selected coverage bins for LP-01

`properties.pseudo` gives language-neutral examples of properties and coverage. The executable part of this exercise is `check.py`. It models the binary behavior of LP-01 in ordinary Python, counting property activations and bin hits. This host model executes neither the pseudocode nor C# HDL. The exercise covers neither HDL simulation, formal proof, synthesis nor hardware testing.

## Behavior covered by the check

The interface contract is in `../measurement-station/architecture.md`. A set `pending` bit indicates an occupied entry and a valid output. Both transfer conditions require `reset=0`. Reset takes priority on a rising edge, clearing the entry and canceling its transaction. The ready equation is `in_ready = !pending || out_ready`. After the edge that accepts an input, the buffer holds its eight-bit complement. Inputs are stable at each edge under consideration. During a stall, the sender holds the offered word until acceptance unless reset cancels it. The test specifies the initial observations `pending=1`, `data=A5`. Physical power-up values are outside this assumption.

The check uses two properties.

- **P-RESET.** If `reset=1` on an active edge under observation, `pending` must be 0 after that edge's state update. This predicate checks that validity clears. Transfer accounting and coordinated cancellation require separate checks.
- **P-STALL.** If `reset=0`, `pending=1` and `out_ready=0` before an edge, `pending=1` and the valid data word must remain unchanged after that edge's state update. Reset on this edge takes priority and disables P-STALL. “After” means the agreed stable observation point. Mapping it to a particular C# HDL scheduler phase requires a separate definition. A test that observes only **after** a further edge must also account for reset and other events at that further edge.

The model counts activations separately from successful checks. A run with no reset or stall edges has not exercised the corresponding property. An implication whose antecedent never holds can still be formally true (*vacuous pass*). Three successful checks on this trace do not constitute a universal proof.

## Six selected transition bins

Each binary edge falls into exactly one bin. Classification checks reset first. With reset inactive, `pending`, `out_ready` and `in_valid` distinguish the cases. Input and output words and the exact number of consecutive stalls have no bins of their own. When the buffer is empty, the choice depends on `in_valid`. With a full, blocked buffer, `in_valid` does not affect the bin. The coverage denominator is the **six defined bins**. It does not count all possible data values, combinations or test cases.

| Bin | Condition before the edge | Expected count |
| --- | --- | ---: |
| reset | reset=1, other values arbitrary | 1 |
| empty_idle | reset=0, pending=0, in_valid=0 | 1 |
| fill | reset=0, pending=0, in_valid=1 | 1 |
| stall | reset=0, pending=1, out_ready=0 | 2 |
| replace | reset=0, pending=1, out_ready=1, in_valid=1 | 1 |
| drain | reset=0, pending=1, out_ready=1, in_valid=0 | 1 |

Expected coverage is `6/6 = 100 %` of the selected bins. The hit counts add up to seven edges. This percentage makes no claim about coverage of every value, reset position, sequence, property or implementation defect.

| Edge | reset | in_valid / in_data | out_ready | pending / data before edge | Bin | pending / data after edge |
| ---: | ---: | --- | ---: | --- | --- | --- |
| 0 | 1 | 1 / 80 | 1 | 1 / A5 | reset | 0 / invalid |
| 1 | 0 | 1 / 12 | 0 | 0 / invalid | fill | 1 / ED |
| 2 | 0 | 1 / 34 | 0 | 1 / ED | stall | 1 / ED |
| 3 | 0 | 1 / 34 | 0 | 1 / ED | stall | 1 / ED |
| 4 | 0 | 1 / 34 | 1 | 1 / ED | replace | 1 / CB |
| 5 | 0 | 0 / 00 | 1 | 1 / CB | drain | 0 / invalid |
| 6 | 0 | 0 / 00 | 0 | 0 / invalid | empty_idle | 0 / invalid |

The independent expected data values follow from `12 XOR FF = ED` and `34 XOR FF = CB`. Edge 0 cancels the previous entry and counts no transfer. Edge 4 delivers the old ED and accepts 34 on the same edge. P-RESET activates once and P-STALL twice. All three checks pass in the normal run.

## Running the checks and exposing a coverage gap

Use Python 3.9 or later. Run these commands from the edition root.

```sh
python3 examples/coverage/check.py
python3 examples/coverage/check.py --inject-fault stall
python3 examples/coverage/check.py --inject-fault data
python3 examples/coverage/check.py --demonstrate-gap
```

The normal run reports `PASS: 6/6 bins`, the six hit counts and `3/3 property checks`, with exit code 0. The `--inject-fault stall` variant overwrites ED with CB under backpressure. P-STALL detects the error at edge 2 and the program exits with code 1. The `--inject-fault data` variant stores the original input word instead of its complement. The independent data comparison detects `12` in place of `ED` at edge 1 and the program exits with code 1.

The `--demonstrate-gap` run uses the same data fault. It first counts **only the two named properties and the six bins**. All 6 bins receive a hit and all 3 activated checks pass. The separate data comparison then produces the counterexample `expected ED, observed 12`. The demonstration exits with code 0 because it successfully exposed the expected coverage gap. The faulty implementation still fails its functional requirement. HDL verification needs its own executed tests and a defined timing and observation contract.
