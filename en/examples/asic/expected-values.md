# EX-020 — Checking a fictional ASIC handoff plan for consistency

`handoff.json` is a machine-readable inventory for a possible ASIC handoff of the LP-01 measurement station. The inventory describes a fictional plan. The checklist in `handoff-checklist.md` sets out what the partners would need to agree for each role. The separate host program `check.py` validates the structure defined here. EDA and sign-off require their own tools.

The expected configuration is LP-01 with an eight-bit datapath, a shared rising clock edge, synchronous active-high reset and a combinational path from `out_ready` to `in_ready`. Reset cancels pending transactions as agreed by both endpoints. No transfer counts on a reset edge. The 100 MHz clock is an assumption for this exercise. The process design kit (PDK), libraries and minimum and maximum external I/O delays are unspecified (`null`).

The inventory must contain exactly one entry for each role listed below: `rtl-export`, `interface-contract`, `timing-constraints`, `technology-profile`, `verification-plan` and `report-index`. Each entry must carry the status `planned` and the field `artifact: null`. The validator compares the configuration and interface contract against independently specified expectations and against each other. It checks for missing or duplicate roles and rejects an unsupported claim of delivery. It does not look for real deliverables or examine reports. Validating an actual handoff package requires implementing and running those checks separately.

Use Python 3.9 or later. Run the following commands from the edition root.

```sh
python3 examples/asic/check.py
python3 examples/asic/check.py --inject-fault missing-artifact
python3 examples/asic/check.py --inject-fault contract-mismatch
python3 examples/asic/check.py --inject-fault false-delivery
```

| Case | Independently expected finding | Exit code |
| --- | --- | --- |
| Unmodified plan | `PASS: EX-020 fictional handoff plan is consistent; host check only` | 0 |
| `missing-artifact` | The inventory entry for `rtl-export` is missing. | 1 |
| `contract-mismatch` | The interface width of 16 conflicts with the expected and configured width of 8. | 1 |
| `false-delivery` | The status `delivered` for `rtl-export` makes an unsupported delivery claim. | 1 |

The program injects each fault in memory and leaves the files intact. The first fault removes an **inventory entry**. Detecting it tells us nothing about the presence of a physical file. Other inconsistencies may go undetected. A passing result says nothing about synthesis, timing closure, physical sign-off or approval for manufacture.
