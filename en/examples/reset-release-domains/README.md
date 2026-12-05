# EX-096 — Reset release in two domains

[Example index](../../EXAMPLES.md)

- [BoardHardware.cs](BoardHardware.cs)
- [Hardware.cs](Hardware.cs)
- [flow.pseudo](flow.pseudo)
- [check.py](check.py)

```sh
python3 examples/reset-release-domains/check.py
```

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id EX-096 --tool-root OSS_CAD_SUITE
```
