# EX-015 — Verification plan and host regression for LP-01

This plan links the requirements and test cases in the [LP-01 contract](architecture.md) to repeatable checks. The programs launched by `regression.py` execute Python host models or check their behavior. The listing `regression.pseudo` describes the procedure as pseudocode. This regression evaluates the host models. Native behavior, HDL simulation, synthesis, timing, CDC and operation on a board each require a separate check of the C# HDL implementation.

## Prerequisites and test strategy

The binary host model uses eight-bit input, a single-entry buffer, rising active edges and synchronous active-high reset. A transfer requires `reset=0` and `valid=ready=1` before the edge. Reset aborts a pending entry under a coordinated reset contract. When the buffer is full and `out_ready=0`, output valid and data must hold. When both interfaces transfer at once, the receiver takes the old output, and the buffer stores the complement of the new input. A newly accepted input cannot pass through on the same edge. Before-edge and after-edge observations describe when to inspect the host functions. An HDL testbench must select corresponding simulator phases.

The baseline check in `check.py` compares the state transition function with a separate queue model for 1,048,576 binary single steps and an independently specified six-edge trace. The program `additional_cases.py` adds three directed sequences with independently specified expectations. EX-011 through EX-013 cover a twelve-edge scoreboard trace, selected properties and diagnosis of an injected fault. EX-014 adds a narrower one-bit model comparison. Although these checks use separate expected values, they can still share an incorrect assumption. Independent technical review provides a separate check on the contract. The pseudocode listings are specifications.

Each of the three additional sequences starts with the explicitly assumed empty state `pending=0`, `data=00` and reset 0. Physical power-up values are unspecified.

| Sequence | Expected behavior | Purpose |
| --- | --- | --- |
| `separate-values` | Inputs `00`, `FF`, `12`, with separate deliveries `FF`, `00`, `ED` | In particular, observe the result of `FF→00` on the host output. A buffered result that is later aborted would leave delivery untested. |
| `continuous-replace` | Inputs `10`, `20`, `30`, `40` and outputs `EF`, `DF`, `CF`, `BF` | After filling the buffer, exercise three consecutive simultaneous output and input transfers. |
| `single-stall` | `A5→5A`, one stalled edge with `34` held, then `5A` out and `34` in simultaneously, and finally `CB` out | Exercise exactly one stall plus acceptance, replacement and delivery against independent expectations. |

These three traces cover **15 edges** in total. With `--inject-fault`, the stall mutation overwrites the pending `5A` with `CB`. The additional check detects the mismatch at edge 1 of `single-stall`.

## Mapping to requirements and planned tests

| Requirement | Host evidence and scope |
| --- | --- |
| LP-R01. Complement and exactly one result per input unless aborted | Single transitions cover every binary input word. `separate-values` verifies `00→FF`, `FF→00` and `12→ED`. EX-011 also tracks aborted words. Long sequences and HDL execution require their own checks. |
| LP-R02. Preserve order and avoid unintended loss or duplication | EX-011 expects `ED`, `CB`, `FF` and `5A` and accounts for aborts. `continuous-replace` follows four distinct results. These bounded traces cover selected sequences. |
| LP-R03. Hold during a stall | The single-step check, `single-stall`, two stalled edges in EX-011/EX-013 and activated P-STALL checks in EX-012 detect the relevant stall mutations. They assume binary inputs and the specified host observation points. |
| LP-R04. Simultaneous replacement | EX-011 and `continuous-replace` exercise replacement. A targeted EX-011 mutation drops the new input and is detected. Implementation timing needs separate verification using the target tools. |
| LP-R05. Reset and abort | The baseline check and EX-011 cover a full buffer with ready and valid high while reset suppresses both transfers. They detect the reset mutation. Physical reset release and partner coordination require their own checks. |
| LP-R06. Minimum latency and attainable throughput | EX-011 checks that an empty buffer has no fall-through. Once it fills, `continuous-replace` shows three successive edges with both an input and an output transfer. Physical timing and continuous partner readiness are separate assumptions. |

| Test ID | Host cases exercised | Boundary of the result |
| --- | --- | --- |
| LP-T01 | `separate-values` accepts and delivers `00→FF`, `FF→00` and `12→ED` on separate edges. | A C# HDL execution and comparison across target profiles require separate runs. |
| LP-T02 | EX-011/EX-013 hold the old value across multiple stalled edges, count no transfers and exercise targeted stall faults. | X/Z, arbitrary stall duration and physical timing remain outside these cases. |
| LP-T03 | EX-011 checks order, simultaneous exchange and abort accounting. `continuous-replace` adds another sequence. | Bounded traces leave other sequences unexamined. |
| LP-T04 | EX-011 applies reset to a full buffer with a ready receiver, suppresses transfers and tests the reset mutation. | Verify coordination and physical reset behavior at the connected endpoints. |
| LP-T05 | `continuous-replace` uses four distinct inputs, three consecutive exchanges and in-order outputs. An input can transfer out only at a later edge. | Progress depends on receiver readiness. |
| LP-T06 | Directed runs cover no stall, `single-stall`, two stalled edges in EX-011/EX-013 and a reset abort in EX-011. | Other stall durations, unknown values and simulator sampling need additional checks. |

LP-T01–T06 identify **host tests and their scope** here. Single-step enumeration includes isolated input combinations whose use in a longer sequence would require the sender to obey the hold contract. The regression does not enumerate every possible long transaction sequence. EX-014 compares an abstract one-bit model with an identity relation between states. Its counts apply to that abstraction and cannot be carried over to the eight-bit HDL design.

## Reproducing the regression and reading the results

Use Python 3.9 or later. Run the commands from the edition root. The regression launches each child program with the same Python interpreter. For every check it tests the actual exit code and one or more distinctive output strings. A timeout after 60 seconds, launch failure, unexpected exit code or missing marker fails the regression. It runs the remaining checks after a failure and exits with code 0 only if every observed result matches its expectation.

```sh
python3 examples/measurement-station/regression.py
python3 examples/measurement-station/regression.py --self-test-failure
```

The normal regression records **19/19** expected results and prints `PASS: 19/19 regression checks; host models only` with exit code 0. This count includes successful child programs and deliberately faulty runs expected to exit with code 1. A mutation test marked `PASS` means that the check detected the injected fault as expected.

The `--self-test-failure` option changes one of the regression's expected output markers in memory. The underlying baseline check still returns exit code 0. The regression must detect the missing marker, print `FAIL: 1/19 regression checks; host models only` and exit with code 1. This verifies propagation of an unexpected result while preserving both files and the model under test. Other failures of the regression itself remain possible.

The 19 checks break down as follows.

- LP-01 baseline and its targeted stall mutation — 2.
- Three additional traces in one run and their stall mutation — 2.
- EX-011 normal run and four mutations for stall, reset, replacement and fall-through — 5.
- EX-012 normal run, two mutations and a coverage-gap demonstration designed to succeed — 4.
- EX-013 corrected trace and stall mutation — 2.
- EX-014 complete finite comparison, mutation, and bounded mutation searches to depths 1 and 2 — 4. The depth-1 run exits with code 0 as expected, although the search at depth 2 finds the fault. The shallower search establishes no unbounded equivalence.

A result pertains to the source files and environment used for that execution. For an implementation run, record the source and profile versions, API, time and value contracts, tool versions, stimulus, observation phase, expected and actual results, and target configuration. HDL verification, synthesis, timing, CDC/RDC and board operation need evidence from their respective flows.
