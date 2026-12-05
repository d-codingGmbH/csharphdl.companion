# EX-027 — Clock domains and synchronization

[Example index](../../EXAMPLES.md)

- [Hardware.cs](Hardware.cs)
- [check.py](check.py)
- [expected-values.md](expected-values.md)
- [synchronizer.pseudo](synchronizer.pseudo)

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id EX-027
```

## Additional checks

```sh
python3 examples/cdc-rdc/check.py
```

[Exchange a clock and reset boundary](clock-domain-lab/README.md)
