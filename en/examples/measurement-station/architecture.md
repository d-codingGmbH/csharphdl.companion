# Teaching project LP-01 — Measurement station architecture contract E0

The equations and tables specify the behavior that the RTL design and its tests must reproduce. This document supplies the expected values independently of the C# HDL implementation. Simulation, synthesis, timing analysis and testing on hardware each produce a different kind of evidence. A comparison with the implementation must identify its API and the phase at which its values are observed.

## Purpose and scope

LP-01 processes one eight-bit digital measurement word per transaction. Its first stage inverts all eight bits and holds the result in a single entry until the receiver accepts it. This data path illustrates digital processing. Sensor quality, calibration, units and measurement accuracy are outside its scope. The stage uses a shared rising clock edge and a synchronous active-high reset. All signals are binary and stable at the edge under consideration. E0 leaves X/Z, input changes coincident with an edge and physical timing limits unspecified.

## Interfaces

| ID | Direction and width | Contract |
| --- | --- | --- |
| IF-01 | Inputs `in_valid` (1), `in_data` (8), output `in_ready` (1) | An input transfer occurs at an active edge exactly when `reset=0 && in_valid=1 && in_ready=1`. The interface treats `in_data` as an unsigned bit pattern. Bitwise inversion gives the same bits under either signed or unsigned interpretation. |
| IF-02 | Outputs `out_valid` (1), `out_data` (8), input `out_ready` (1) | An output transfer occurs at an active edge exactly when `reset=0 && out_valid=1 && out_ready=1`. The contract specifies `out_data` only when `out_valid=1`. Its value is unspecified when `out_valid=0`. |
| IF-03 | Inputs `clock`, `reset` (1 each) | Both interfaces use the same rising edge. At an edge with reset=1, the buffer becomes empty and its pending item is aborted. Neither interface counts a transfer at that edge, even if `ready` and `valid` were both 1 before it. |

The sender and receiver share the same reset and abort contract. They either apply reset in a coordinated manner or use a separately specified abort notification. LP-01 has no notification line or autonomous error or retry indication. An aborted transaction counts as undelivered. The surrounding system must define any retry.

The sender holds `in_valid` and `in_data` stable while a valid input awaits acceptance, unless coordinated reset aborts the transaction. The sender must avoid a combinational path from `in_ready` to `in_valid`. For this baseline profile, the receiver must also avoid combinational paths from `in_valid` or `in_ready` to `out_ready`. There is no combinational path from `out_ready` to `out_valid`. The specified combinational path `out_ready → in_ready` needs examination when connecting stages, so that the resulting design satisfies timing and contains no combinational loops.

## Requirements and state transition function

- **LP-R01.** Each accepted input `x` produces exactly one eight-bit buffered result `x XOR FF` unless reset aborts it. Delivery requires the receiver to be ready at a subsequent edge. The result can remain pending indefinitely.
- **LP-R02.** The station preserves order and avoids unintended duplication or loss. The partner must account for reset aborts according to its protocol.
- **LP-R03.** With a full buffer and `out_ready=0`, `out_valid=1` and `out_data` remain stable. The station accepts no further input during that stall unless reset intervenes.
- **LP-R04.** The receiver can accept the output at the same edge that the station accepts a new input. The new result replaces the old one without an intervening empty cycle.
- **LP-R05.** Reset takes priority, empties the buffer at the edge and suppresses both transfers. The data register can hold its value during reset. That value is invalid while the buffer is empty.
- **LP-R06.** With a continuously valid input, a continuously ready receiver and no reset, the full stage can transfer one word per active edge. Latency from input acceptance to output acceptance is at least one clock interval. Backpressure can increase it.

The state consists of `pending` (1 bit) and `data` (8 bits). The stable output functions are `out_valid = pending`, `out_data = data` and `in_ready = !pending || out_ready`. The data word is ignored when `pending=0`. Values on the left of the table describe the state before the edge. The transfer events `accept_in` and `accept_out` include the `reset=0` condition defined above.

| Reset | pending | out_ready | in_valid | accept_in / accept_out | State after the edge |
| --- | --- | --- | --- | --- | --- |
| 1 | any | any | any | 0 / 0 | pending=0, data holds |
| 0 | 0 | any | 0 | 0 / 0 | pending=0, data holds |
| 0 | 0 | any | 1 | 1 / 0 | pending=1, data=in_data XOR FF |
| 0 | 1 | 0 | any | 0 / 0 | pending=1, data holds |
| 0 | 1 | 1 | 0 | 0 / 1 | pending=0, data holds |
| 0 | 1 | 1 | 1 | 1 / 1 | pending=1, data=in_data XOR FF |

With an empty buffer, `out_ready` does not affect input acceptance. With a full stalled buffer, either `in_valid` value is possible. The sender holds its data when `in_valid=1`. The table covers only binary cases. The data retained during reset is deliberately invalid. Without an explicit power-up guarantee, the value of `pending` before the first effective reset is unspecified. A trace therefore supplies its initial state, for example by applying reset or explicitly setting `pending=0`.

## Independently derived expected trace

Immediately before edge 0, assume `pending=1` and `data=A5`, representing a transaction already accepted and still awaiting delivery. Each hexadecimal word is eight bits wide. Reset at edge 0 aborts that transaction and cancels the offered input according to the reset protocol. The sender then offers `34` and holds it through both stalled edges until acceptance.

| Edge | reset | pending before | in_valid / in_data | out_ready | in_ready / out_valid before edge | Accepted output | State after edge |
| ---: | ---: | ---: | --- | ---: | --- | --- | --- |
| 0 | 1 | 1 | 1 / 80 | 1 | 1 / 1 | none | pending=0, data=A5 |
| 1 | 0 | 0 | 1 / 12 | 0 | 1 / 0 | none | pending=1, data=ED |
| 2 | 0 | 1 | 1 / 34 | 0 | 0 / 1 | none | pending=1, data=ED |
| 3 | 0 | 1 | 1 / 34 | 0 | 0 / 1 | none | pending=1, data=ED |
| 4 | 0 | 1 | 1 / 34 | 1 | 1 / 1 | ED | pending=1, data=CB |
| 5 | 0 | 1 | 0 / any | 1 | 1 / 1 | CB | pending=0 |

The expected data follows from `12 XOR FF = ED` and `34 XOR FF = CB`. Edge 0 shows reset priority. Even though `in_ready=out_valid=1`, neither transfer counts. At edges 2 and 3, a model that stores the unaccepted input would change the old output, which must remain `ED`. At edge 4 the receiver takes `ED` as the station accepts `34`. At edge 5 the receiver takes `CB`. The empty buffer has no combinational fall-through. An accepted input becomes visible in the buffer after its acceptance edge and can transfer out at a later edge. This table supplies hand-derived expectations for comparison with a simulator.

## Test plan and design stages

| Test ID | Requirement / interface | Independent expectation and fault distinguished |
| --- | --- | --- |
| LP-T01 | R01, IF-01/02 | Derive the inverted result independently for 00→FF, FF→00 and 12→ED. Accept each input and deliver its output on separate edges. |
| LP-T02 | R03, IF-02 | Over several stalled edges, pending and data hold and neither interface transfers. This detects an overwrite during a stall. |
| LP-T03 | R02/R04/R06 | The trace above delivers ED then CB, with simultaneous exchange at edge 4. Check for dropped or duplicated transfers. |
| LP-T04 | R05, IF-03 | Apply reset with a full buffer and a ready receiver. Both transfer counters hold and the buffer becomes empty. This detects lost reset priority. |
| LP-T05 | R01–R06 | Keep ready and valid high and send distinct data. After filling, check for one output and one input transfer per edge, preservation of order and the minimum latency. |
| LP-T06 | R01/R03 | Exercise 0, 1 and multiple stall cycles and a separate reset abort. Compare data and valid at the defined observation points. |

| Stage | Design or verification activity |
| --- | --- |
| E0 | Establish the specification and test plan in this document. |
| E1 | Implement baseline RTL in the example folder, check the design corresponding to the pseudocode against the specified API and timing contract, and map it to LP-R01–R06. |
| E2 | Build a self-checking testbench with stimulus, monitor, scoreboard and targeted faults. Record actual runs and results. |
| E3 | Export, synthesize, apply target constraints and follow the timing and FPGA flow for a concrete profile. Identify what the tool reports establish and which physical checks remain. |
| E4 | Connect interchangeable interfaces and migration variants for existing HDL. Compare protocol and behavior for each configuration. |
| E5 | Add memory or a FIFO, clock domains with CDC/RDC and backpressure, and additional protocols. Specify depth, ordering and reset aborts for each extension. |

Each stage builds on the previous one and can change the contract. Adding a FIFO may change capacity and latency. Crossing a clock domain requires appropriate synchronization, reset release and independent physical checks. The list identifies what must be verified for each extension.
