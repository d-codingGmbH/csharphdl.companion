# EX-013 — Diagnosing backpressure with a custom host trace

`diagnosis.pseudo` outlines a language-neutral diagnostic procedure. The separate Python host model in `check.py` generates a custom text table. A C# HDL simulator would require its own waveform capture. The default run uses the corrected model. The `--inject-fault` option activates a specific fault. Both variants use the same independently derived reference trace.

## Assumptions and independent expectations

The contract in `../measurement-station/architecture.md` specifies eight-bit binary data and synchronous, active-high reset. A transfer counts at an edge only when `reset=0` and the corresponding port is both valid and ready. The equations are `in_ready = !pending || out_ready` and `out_valid = pending`. The buffer complements each accepted input and holds a valid output under backpressure. On simultaneous output and input transfers, the receiver takes the **old transaction value** and the buffer stores the result of the new input. This describes which value belongs to which transaction. It imposes no process execution order. On reset, the endpoints coordinate cancellation of a pending entry.

The trace starts from the specified state `pending=1`, `data=A5`. It assumes no physical power-up guarantee. All inputs are stable before their respective edges. During the stall, the sender keeps `34` valid and unchanged until the input accepts it at edge 4. Reset at edge 0 cancels the old `A5` and the simultaneously offered `80` without counting a transfer. In the table, `—` denotes invalid data or the absence of an output transfer.

| Edge | Reset | in_valid / in_data | out_ready | in_ready / out_valid / out_data before edge | Input accepted | Output transferred | pending / valid data after edge |
| ---: | ---: | --- | ---: | --- | ---: | --- | --- |
| 0 | 1 | 1 / 80 | 1 | 1 / 1 / A5 | 0 | — | 0 / — |
| 1 | 0 | 1 / 12 | 0 | 1 / 0 / — | 1 | — | 1 / ED |
| 2 | 0 | 1 / 34 | 0 | 0 / 1 / ED | 0 | — | 1 / ED |
| 3 | 0 | 1 / 34 | 0 | 0 / 1 / ED | 0 | — | 1 / ED |
| 4 | 0 | 1 / 34 | 1 | 1 / 1 / ED | 1 | ED | 1 / CB |
| 5 | 0 | 0 / 00 | 1 | 1 / 1 / CB | 0 | CB | 0 / — |

The expected data values follow independently from `12 XOR FF = ED` and `34 XOR FF = CB`. The input accepts `12` and `34`. The output transfers `ED` and `CB`, in that order. The comparison ignores the invalid data register contents after edge 0 or 5. The host model checks its state at an explicit point after the update. Its choice of observation point makes no claim about a particular C# HDL scheduler.

## Reproducing and locating the first difference

The faulty host model overwrites its data register with the complemented input when `pending=1`, `out_ready=0` and `in_valid=1`. Here `in_ready=0`, so the input has accepted nothing. The first difference occurs **after edge 2**. The valid word is now `CB` where `ED` was expected. Before edge 3 the observer consequently sees `out_data=CB` in place of `ED`. Edge 4 transfers `CB` where the receiver expects `ED`. The newly accepted `34` produces another `CB`, which leaves at edge 5. The faulty output sequence is `CB, CB`.

Examining edge 5 alone could miss the error because the expected value at that point is also `CB`. To isolate the fault, inspect reset, both valid/ready pairs, input data, valid output data, transfer events, and state before and after each edge. Here the combination of `in_valid=1`, `in_ready=0` and a change to stored data exposes the violation of the hold requirement. A waveform viewer can display analogous observations from an actual simulator. Its capture, observation phases and tool configuration must be documented separately.

During a stall, the corrected variant holds `pending` and `data`. It loads only on an accepted input and clears the entry on reset or on an output transfer with no replacement. Rerunning the same trace checks this correction for the stated host model and cases.

## Running the checks and reading the columns

Use Python 3.9 or later. Run these commands from the edition root.

```sh
python3 examples/debugging/check.py
python3 examples/debugging/check.py --inject-fault
```

The normal run prints six rows and `PASS: 6 expected edges; corrected Python host model only`, then exits with code 0. The fault run prints all six rows, reports `FAIL: earliest difference edge 2` with expected and observed records, and exits with code 1. The first reported difference is the state after edge 2. Subsequent rows remain visible for diagnosis.

In the output, `rst` is reset, `iv` is input valid, `data` is the offered input word, `or` is output ready (`out_ready`), `ir` is input ready (`in_ready`), and `ov` is output valid. The column `out` gives the valid output value before the edge, `in` marks input acceptance and `delivered` records a transferred output value. The columns `after_valid` and `after_data` describe the valid entry after the edge. The marker `--` indicates invalid data or no output transfer. These columns form a custom text trace rather than a standard waveform file.

This deterministic test covers six binary edges. Its scope excludes complete functional correctness, X/Z behavior, simulator time resolution, synthesis, timing, CDC and hardware operation. Debugging an actual C# HDL design requires the implementation, an agreed observation contract and results from running the specified tool configuration.
