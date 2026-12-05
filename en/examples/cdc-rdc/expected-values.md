# EX-027 — Sampling a level and missing a short pulse

This host model illustrates ideal digital sampling of a single signal level through two stages in the destination clock domain. `synchronizer.pseudo` is a language-neutral sketch. The Python check exercises its own model against the hand-derived trace below. It performs no HDL compilation or tests of a physical circuit, clock-domain crossing or reset release.

## Assumptions and expected values

Time is in arbitrary units. The destination samples at t = 2, 6, 10, 14, 18, 22, 26 and 30, at a constant interval of 4. Both stages are 0 before the first sample. The model omits reset assertion and release during operation. The source changes strictly between sampling instants. At each sample, stage 1 captures the source level and stage 2 captures the **old** value of stage 1. Both state updates occur simultaneously in the model. Downstream synchronous logic sampling on the same edge can still see the old value of stage 2.

In the level test, the input is 1 from t = 3 until just before t = 19, and 0 otherwise. The independently derived trace is as follows.

| t | Input | Stage 1 after the edge | Stage 2 after the edge |
|---:|---:|---:|---:|
| 2 | 0 | 0 | 0 |
| 6 | 1 | 1 | 0 |
| 10 | 1 | 1 | 1 |
| 14 | 1 | 1 | 1 |
| 18 | 1 | 1 | 1 |
| 22 | 0 | 0 | 1 |
| 26 | 0 | 0 | 0 |
| 30 | 0 | 0 | 0 |

In the second run, the input is 1 only during 7 ≤ t < 9. The pulse lies entirely between the samples at t = 6 and t = 10. Both stages remain 0 at all eight samples. The pulse occurred, yet the destination never observed it. Reliable event transfer needs a suitable contract beyond level synchronization alone. An acknowledgment protocol is one possible choice.

## Running the checks

Use Python 3 from the edition root.

```sh
python3 examples/cdc-rdc/check.py
python3 examples/cdc-rdc/check.py --fault cascade
```

The normal run displays both traces, reports `PASS: EX-027 level trace matches and short pulse is missed; host model only` and exits with code 0. With `--fault cascade`, stage 2 reads the newly sampled value of stage 1. In the level test, stage 2 then changes too early at t = 6 and t = 22. Comparison with the expected values flags both differences and returns 1. The short pulse alone cannot detect this mutation because it is absent at every destination edge. An unrecognized command-line option produces exit code 2.

The model treats levels as ideal zeros and ones. It omits metastability, resolution time, analog effects, setup and hold violations, placement and clock uncertainty. It calculates neither a failure probability nor a mean time between failures (MTBF). CDC or RDC sign-off, real reliability estimates and correct handling of reset require a specified design, suitable tools, technology assumptions and documented checks.
