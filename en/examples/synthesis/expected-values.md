# EX-017 · Reading an export sketch and a fictional synthesis report

This **teaching example** describes LP-01 at two widths. `export.pseudo` is a design sketch. `report.json` is a fictional report with no associated synthesis tool or target device. Its diagnostic codes were written for the exercise. The separate `Hardware.cs` file contains the C# HDL implementation. Reading this illustrative report requires only the host check below.

The sketch has one state bit, `pending`, and a `WIDTH`-bit data register. `out_valid = pending` indicates when `out_data` is valid. On a rising edge with reset asserted, `pending` clears, both transfer conditions qualified by `not reset` are false, and the data register holds its value. An accepted input loads its bitwise complement. On simultaneous input and output transfers it replaces the previous word. The expression `in_ready = !pending || out_ready` introduces a combinational path from the downstream receiver to the upstream sender. Its connectivity and timing must be checked when integrating the module.

The sketch permits `1 <= WIDTH <= 32`. The report considers **only 4 and 8** as separate cases. The declarations account for `1 + WIDTH` logical state bits. Optimization, technology mapping and the target architecture determine how many flip-flops, LUTs or other resources an implementation actually uses.

| Case | Independently derived expectation |
| --- | --- |
| WIDTH=4 | 1 state bit for `pending` + 4 for `data` = 5 declared bits |
| WIDTH=8 | 1 state bit for `pending` + 8 for `data` = 9 declared bits |
| Both | `COMBINATIONAL_READY_PATH` identifies the ready path in this exercise. `SYNCHRONOUS_VALID_RESET` describes the synchronous reset of the valid bit. |

The host check compares the cases, the derived state widths and the specified list of fictional diagnostics. It does not evaluate the pseudocode, compare its behavior with the contract or predict the messages produced by a particular synthesis tool. The ready-path message illustrates a point to check. For a real synthesis run, review the actual diagnostics against the acceptance criteria for the selected tool and target.

This check requires Python 3.9 or later. Run it from the root of the example collection.

```sh
python3 examples/synthesis/check.py
python3 examples/synthesis/check.py --inject-fault
```

| Run | Expected output | Exit code |
| --- | --- | --- |
| Original report | `PASS: EX-017 fictional report matches expected cases; host check only` | 0 |
| Injected fault | `FAIL: width 8: diagnostic inventory mismatch; host check only` | 1 |

The fault case removes the ready-path diagnostic for WIDTH=8 in an in-memory copy. It tests whether the missing diagnostic is reported and preserves the files on disk. A successful host check covers only its specified expectations. Functional equivalence, synthesis, timing and operation on hardware each require appropriate independent observations from an identified language, tool and target configuration.
