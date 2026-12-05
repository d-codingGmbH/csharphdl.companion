# EX-008 · Expected state-machine trace

The controller handles at most one transaction at a time. In the settled current state, `ready` is 1 exactly in IDLE and `valid` is 1 exactly in DONE. Both outputs are 0 in BUSY and in the invalid binary encoding 11. The controller samples `req` in IDLE, `finish` in BUSY and `ack` in DONE. Reset high selects IDLE on the rising edge. With reset low, encoding 11 also returns to IDLE on the next rising edge for any combination of req, finish and ack. Inputs are binary and stable at the edge. The trace leaves X/Z and inputs changing at the edge unspecified.

The encoding is IDLE=00, BUSY=01, DONE=10, invalid=11. With reset=0, an IDLE edge with req=1 accepts a request, a BUSY edge with finish=1 registers completion, and a DONE edge with ack=1 accepts the response. With reset=1, synchronous reset takes priority and none of these events occurs, even if ready or valid was still 1 before the edge. Each event depends on the state *before* the edge. An ack asserted together with finish=1 in BUSY cannot consume the response that becomes available in DONE after the edge.

Start in IDLE before edge 1. The trace explicitly includes inputs that the current state ignores so that the priority rules can be checked.

| Edge | Before | reset | req | finish | ack | After | ready, valid after |
| ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 | IDLE | 0 | 1 | 0 | 0 | BUSY | 0, 0 |
| 2 | BUSY | 0 | 0 | 0 | 0 | BUSY | 0, 0 |
| 3 | BUSY | 0 | 0 | 1 | 1 | DONE | 0, 1 |
| 4 | DONE | 0 | 0 | 0 | 0 | DONE | 0, 1 |
| 5 | DONE | 0 | 1 | 0 | 1 | IDLE | 1, 0 |
| 6 | IDLE | 0 | 0 | 0 | 0 | IDLE | 1, 0 |

Edge 3 exposes the fault of consuming `ack` immediately in BUSY. The correct next state is DONE. The faulty controller would skip straight to IDLE. At edge 5 the controller ignores `req`. A new request can be accepted at a subsequent edge in IDLE. A sender that still holds `req=1` at that edge requests another transaction under this contract. The sender must update its request signal according to the interface protocol to avoid unintended repeats.

Additional independent boundary cases:

- From BUSY, reset=1 and finish=1 select IDLE.
- From 11, reset=0 selects IDLE for all binary inputs. Before the edge, ready=0 and valid=0.
- Reset aborts an outstanding transaction. The peer must learn of the abort through a shared reset protocol or a separate channel. EX-008 defines no abort channel. Any retry policy belongs to the enclosing interface contract.
- From IDLE, reset=1 and req=1 leave the controller in IDLE without accepting a request, although ready was 1 before the edge.
- From DONE, reset=1 and ack=1 select IDLE without accepting the response, although valid was 1 before the edge.

These expected values are derived independently of the implementation. The state diagram and pseudocode explain the contract, and `Hardware.cs` contains the executable C# HDL module. A native test requires a defined API and observation phase. X/Z behavior, physical fault protection, synthesis and timing each require their own specification or checks.

`python3 check.py` compares a separate Python reference model with the explicit transition and output tables for all 64 binary combinations of state encoding and inputs. It checks outputs for the state **before** the edge. `python3 check.py --inject-fault` deliberately mishandles simultaneous `finish` and `ack` in BUSY. The mismatch must produce exit code 1. This host check exercises the Python model. Native HDL simulation and synthesis are separate operations.
