# EX-009 · Expected values and host checks for common RTL errors

`width.pseudo` and `buffer.pseudo` are **non-executable** design notes. They illustrate two independent contracts and deliberately faulty alternatives. `check.py` runs separate Python host models. The C# HDL hardware source is provided alongside these files.

## A · Parameterized bitwise inversion

The contract permits `W=1..32` and binary words with `0 ≤ x < 2^W`. The expected value is `2^W − 1 − x`, which must fit in W bits. The mathematical contract leaves the choice of HDL operators and the diagnostics for invalid parameters to the implementation. A fixed mask of `FF` happens to work at W=8.

| W | x | Expected | Fixed mask FF |
| ---: | --- | --- | --- |
| 1 | 0 | 1 | FF, exceeds one bit unless truncated |
| 8 | 12 | ED | ED, the fault is hidden |
| 12 | 012 | FED | 0ED |

The bit patterns are hexadecimal and W is decimal. At W=1, explicit truncation after the operation can hide the error in this case. At W=12, the upper bits still fail to invert. No implicit type conversion is assumed here.

## B · Three distinct faults in LP-01

Each row starts from a separate edge. Before the edge, `pending=1`, the valid output word is `ED`, `in_valid=1` and the offered input word is `34`. Data and control signals are binary and stable at the edge. The expected results follow from the measurement station contract in `architecture.md`.

| Case | reset | out_ready | Input/output transfer | State after edge | Fault exposed |
| --- | ---: | ---: | --- | --- | --- |
| Stall | 0 | 0 | 0 / 0 | Valid, ED | Overwriting the entry with CB without accepting an input |
| Reset | 1 | 1 | 0 / 0 | Empty, data register holds ED | Counting a transfer during reset |
| Replacement | 0 | 1 | 1 / 1, output ED | Valid, CB | Clearing the newly accepted entry |

Reset overrides the visible ready/valid combination. The surrounding system needs an agreed abort protocol. An empty buffer has no combinational bypass. Stall duration and transaction latency describe protocol behavior. Physical timing closure requires a separate analysis.

## Running the checks

Run these commands from this directory with Python 3.

```sh
python3 check.py
python3 check.py --inject-fault width
python3 check.py --inject-fault stall
python3 check.py --inject-fault reset
python3 check.py --inject-fault replace
```

The first command must print `PASS` and exit with code 0. It covers every input for W=1..16, boundary values for W=17, 24 and 32, rejection of W=0 and 33, and 144 buffer transitions. It also checks that all four faults can be detected. Each `--inject-fault` command must print `FAIL` and exit with code 1. The reference for the inversion is the mathematical result. The buffer reference is a separate single-entry queue model. Only W=1..16 receive exhaustive input coverage. Larger widths use selected boundary cases. Native HDL behavior and observation phases, operator semantics, X/Z handling, synthesis, timing and physical reliability require checks of the corresponding hardware and tool configuration.
