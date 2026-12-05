# EX-011 — A self-checking testbench for LP-01

The language-neutral plan in `testbench.pseudo` describes stimulus and checks. The Python program `check.py` executes two separate host models. One models the single-entry buffer. The scoreboard maintains expected transactions in a one-entry queue. Both are compared with the independently specified trace below. This host check runs independently of the C# HDL implementation and HDL simulators.

## Prerequisites and expected trace

The [LP-01 contract](../measurement-station/architecture.md) specifies that each eight-bit input is inverted bitwise. The valid bit `pending` and the data register update at a shared rising edge. The output relations are `in_ready = !pending || out_ready` and `out_valid = pending`. A transfer requires `reset=0` and `valid=ready=1` **before** the edge. When `out_valid=0`, `out_data` is invalid and excluded from the comparison. Reset takes priority and aborts a pending output. Both partners must share this abort contract. An empty buffer that accepts a word can deliver it at a later edge at the earliest. Data is assumed stable at each observed edge. The sender holds `34` throughout the stall. The pre-edge observation and the result after the state update define what to compare. An HDL testbench must select matching simulator phases.

Before edge 0, the trace assumes `pending=1`, `data=A5` and a corresponding scoreboard entry. This specifies an initial condition for the trace, independently of physical power-up. Reset at edge 0 aborts that entry and establishes a known empty state. Reset prevents the acceptance of the offered input words `80` and `56` at their respective edges. Hexadecimal words are eight bits wide. In each column `—` means no transfer, no abort or no valid output value, as applicable.

| Edge | reset | in_valid / in_data | out_ready | in_ready / out_valid / out_data before edge | Input accepted | Output delivered | Reset abort | pending / data after edge |
| ---: | ---: | --- | ---: | --- | --- | --- | --- | --- |
| 0 | 1 | 1 / 80 | 1 | 1 / 1 / A5 | — | — | A5 | 0 / A5 |
| 1 | 0 | 1 / 12 | 0 | 1 / 0 / — | 12 | — | — | 1 / ED |
| 2 | 0 | 1 / 34 | 0 | 0 / 1 / ED | — | — | — | 1 / ED |
| 3 | 0 | 1 / 34 | 0 | 0 / 1 / ED | — | — | — | 1 / ED |
| 4 | 0 | 1 / 34 | 1 | 1 / 1 / ED | 34 | ED | — | 1 / CB |
| 5 | 0 | 0 / 00 | 1 | 1 / 1 / CB | — | CB | — | 0 / CB |
| 6 | 0 | 1 / 00 | 1 | 1 / 0 / — | 00 | — | — | 1 / FF |
| 7 | 0 | 1 / FF | 1 | 1 / 1 / FF | FF | FF | — | 1 / 00 |
| 8 | 1 | 1 / 56 | 1 | 1 / 1 / 00 | — | — | 00 | 0 / 00 |
| 9 | 0 | 1 / A5 | 1 | 1 / 0 / — | A5 | — | — | 1 / 5A |
| 10 | 0 | 0 / 00 | 1 | 1 / 1 / 5A | — | 5A | — | 0 / 5A |
| 11 | 0 | 0 / 00 | 0 | 1 / 0 / — | — | — | — | 0 / 5A |

The expected complements are `12 XOR FF = ED`, `34 XOR FF = CB`, `00 XOR FF = FF`, `FF XOR FF = 00` and `A5 XOR FF = 5A`. Thus the receiver takes `ED, CB, FF, 5A` in that order. At edge 8, reset aborts the `00` result produced by `FF` before delivery. The five inputs accepted during the trace produce four deliveries and one abort. Including the initially pending `A5`, the accounting is `1 initial + 5 accepted = 4 delivered + 2 aborted + 0 pending`.

Edges 2 and 3 test holding a valid result under backpressure. Edges 4 and 7 exercise simultaneous delivery and acceptance. Edge 6 shows that an empty buffer cannot immediately pass through the new word even with a ready receiver. Edges 0 and 8 test reset priority when the visible `ready` and `valid` signals would otherwise allow transfers. The values retained in the data register after reset remain invalid while `pending=0`.

## Host checks and fault cases

The host check requires Python 3.9 or later. Run from the edition root.

```sh
python3 examples/testbench/check.py
python3 examples/testbench/check.py --inject-fault stall
python3 examples/testbench/check.py --inject-fault reset
python3 examples/testbench/check.py --inject-fault replace
python3 examples/testbench/check.py --inject-fault fallthrough
```

The first command prints `PASS: 12 edges; accepted=5 delivered=4 aborted=2; host model only` and exits with code 0. Each of the four injected faults produces `FAIL` with the edge number, observed value and expected value, then exits with code 1. With no mode argument, `--inject-fault` selects the stall fault. The faults overwrite a blocked result, count transfers during reset, lose the replacement on a simultaneous exchange, or allow fall-through from an empty buffer. The argument parser rejects other options.

The comparisons, data and counters describe this binary host trace. Claims about HDL execution, simulator event order, X/Z behavior, synthesis, timing, CDC and hardware require separate checks. For an implementation test, record the API, model and time contracts, observation phase, tool version and actual results.
