# EX-021 — Following a host regression through success and failure

The driver runs five Python host checks from the book in sequence. It identifies each stage, reports diagnostics, stops on failure and propagates the result through its exit status. These checks do not compile C# HDL, invoke EDA or static timing analysis (STA) tools, or exercise an FPGA, board or ASIC. A passing run provides no implementation or sign-off evidence.

## Prerequisites and inputs

Use Python 3.9 or later with its standard library and an intact copy of this edition that includes the example directories listed below. The environment must allow Python to launch subprocesses. The driver uses its own Python interpreter for child processes and sets their working directory to the edition root, located relative to the script. It requires neither network access nor vendor tools. The behavior was checked in the environment used for the run. Other operating systems and execution environments may handle subprocesses or timeouts differently.

| Stage | Host check | What it checks |
| --- | --- | --- |
| EX-016 | `examples/eda/check.py` | Identity of the inputs and planning profile named in the teaching manifest. |
| EX-017 | `examples/synthesis/check.py` | Expected values and diagnostics for a fictional synthesis report. |
| EX-018 | `examples/timing/check.py` | Simplified setup and hold calculation against independent expectations. |
| EX-019 | `examples/fpga/check.py` | Completeness and consistency of a fictional board profile. |
| EX-020 | `examples/asic/check.py` | Inventory and interface consistency of a fictional handoff plan. |

Each stage's `expected-values.md` identifies its files, expectations and scope. The files must agree with the expectations in the individual checks. In particular, EX-016 hashes the contents of two LP-01 inputs and compares the results with the digests in its manifest. The driver leaves its inputs untouched and checks only the files and tools listed.

The driver does not record the exact Python version or the revision or digest of every input and check program. EX-016 checks two files named in its manifest. It does not check the origin or identity of the manifest itself. The manifest therefore cannot identify the complete project revision. A traceable real-world verification record needs the exact interpreter, project and manifest versions, identities of all checks and inputs, execution environment, command line and full results. Review the trustworthiness of those records as well. A version or digest alone cannot establish technical correctness.

## Runs and expected results

Run these commands from the edition root.

```sh
python3 examples/eda-regression/check.py
python3 examples/eda-regression/check.py --inject-fault
python3 examples/eda-regression/check.py --self-test
```

| Run | Expected observation | Exit code |
| --- | --- | --- |
| Normal | EX-016 through EX-020 start and pass in that order. The driver reports `PASS: EX-021 five host checks completed; host checks only`. | 0 |
| `--inject-fault` | EX-016 and EX-017 pass. EX-018 injects its existing minimum-delay fault in memory, reports the discrepancies and exits with 1. The driver prints `STAGE EX-018 FAIL exit 1; host check only` and skips EX-019 and EX-020. | 1 |
| `--self-test` | Two separate child runs exercise the normal and failure cases. The self-test checks the exact stage sequence, statuses and EX-018 diagnostics. It reports `PASS: EX-021 self-test verified normal run and failure propagation`. | 0 |

Fault injection changes only the EX-018 case configuration loaded in memory. Exit code 1 is intentional in this run. The separate self-test returns 0 only when it observes the prescribed failure propagation, including the stop. A failed self-test returns 1. Invalid or conflicting command-line options produce exit code 2.

Each individual host check has a 30-second limit. A timeout, failure to start a subprocess, or exit code other than 0 stops the driver with status 1 and a stage diagnostic. The remaining checks are skipped. The self-test also imposes a 160-second limit on each of its two driver runs. These limits apply to this example. Real tools require their own runtime limits.

## Interpreting the result

A successful run establishes that all five host checks returned successfully for these inputs and this Python environment. It cannot establish the completeness of an actual EDA flow or the correctness, authenticity and physical suitability of all inputs. The example reports, profiles and handoffs are fictional. A passing self-test exercises the specified failure behavior, leaving other possible failures outside its coverage. HDL simulation, synthesis, timing, programming, board tests and ASIC verification each require appropriate tools, specific configurations and documented results.
