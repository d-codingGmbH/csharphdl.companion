# EX-015 / EX-029 / EX-053 / EX-054 / EX-089 / LP-01 — Measurement station teaching project, Ready-valid protocol component, Measurement-station architecture and RTL, Measurement-station transfer traces, Three migration paths, Measurement station regression

[Example index](../../EXAMPLES.md)

- [Hardware.cs](Hardware.cs)
- [baseline-expectations.md](baseline-expectations.md)
- [baseline.pseudo](baseline.pseudo)
- [architecture.md](architecture.md)
- [check.py](check.py)
- [regression.pseudo](regression.pseudo)
- [regression.py](regression.py)
- [verification.md](verification.md)
- [additional_cases.py](additional_cases.py)

```sh
python3 examples/measurement-station/check.py
```

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id LP-01
python3 examples/csharp-hdl/check.py --id EX-029
python3 examples/csharp-hdl/check.py --id EX-053
python3 examples/csharp-hdl/check.py --id EX-054
python3 examples/csharp-hdl/check.py --id EX-089
```
