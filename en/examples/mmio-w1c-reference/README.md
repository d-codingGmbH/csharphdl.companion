# EX-127 — MMIO event register

[Example index](../../EXAMPLES.md)

- [Hardware.cs](Hardware.cs)
- [events.pseudo](events.pseudo)
- [check.py](check.py)
- [expected-traces.json](expected-traces.json)

```sh
python3 examples/mmio-w1c-reference/check.py
```

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id EX-127
```
