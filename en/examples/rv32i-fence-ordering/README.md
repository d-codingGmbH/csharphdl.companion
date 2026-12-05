# EX-125 — RV32I FENCE ordering

[Example index](../../EXAMPLES.md)

- [Hardware.cs](Hardware.cs)
- [ordering.pseudo](ordering.pseudo)
- [check.py](check.py)
- [expected-traces.json](expected-traces.json)

```sh
python3 examples/rv32i-fence-ordering/check.py
```

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id EX-125
```
