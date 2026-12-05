# EX-016 — Reading a manifest and detecting a stale input

This example belongs to the chapter on the EDA flow. It illustrates how a flow can check the identity of inputs to the LP-01 teaching project. The versioned teaching job in `manifest.json` specifies the fictional profile `conceptual-eda-1`, revision 1, and the configuration `lp01-e0-8bit`. The tool, tool version and device are explicitly unspecified (`null`). The four stages have status `planned` and no result artifacts. The manifest version identifies the manifest itself. It gives no C# HDL or EDA tool version.

The manifest names two existing inputs and the SHA-256 digests of their complete file contents: the LP-01 RTL sketch in `examples/measurement-station/baseline.pseudo` and the verification plan in `examples/measurement-station/verification.md`. Both files serve as text inputs to the check. It does not execute the pseudocode. The independent expected configuration specifies LP-01, contract E0, eight data bits, a rising clock edge and synchronous active-high reset. The host check requires this exact profile, configuration, set of roles and paths, and four planned stages. It computes the digests from the known files. A missing or mismatched input, inconsistent profile, or different configuration produces a diagnostic. Input paths are never executed as commands.

Use Python 3.9 or later. Run these commands from the edition root.

```sh
python3 examples/eda/check.py
python3 examples/eda/check.py --inject-fault
```

| Case | Independently expected result | Exit code |
| --- | --- | --- |
| Unmodified inputs and manifest with the identities given above | `PASS: EX-016 planned input identities match; host check only` | 0 |
| `--inject-fault` replaces the expected pseudocode hash in memory with 64 zeros | `FAIL: pseudocode: SHA-256 mismatch; host check only` | 1 |

The fault case leaves the files intact. A normal pass establishes that the bytes read match the digests in the manifest and that the specified identities match expectations. A hash comparison alone establishes neither correctness nor origin or authenticity. Someone who changes the file and its expected hash can make them match again. Intentional changes to the sources require a technical review and a corresponding update to the affected manifest revision. Testing this one failure path leaves other possible error cases untested.

An executable EDA flow requires a versioned language, tool and target profile, a verifiable source configuration, suitable constraints and documented results for each stage. This host check produces no netlist, timing report or bitstream. It does not establish C# HDL simulation, synthesis, timing closure or board operation. `flow.pseudo` describes the check conceptually. The separate Python program implements the input check.
