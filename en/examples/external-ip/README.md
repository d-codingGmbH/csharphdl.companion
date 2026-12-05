# EX-022 / EX-082 — Foreign IP binding, Third-party IP and integration boundaries

[Example index](../../EXAMPLES.md)

- [Hardware.cs](Hardware.cs)
- [check.py](check.py)
- [wrapper.pseudo](wrapper.pseudo)
- [xor8.v](xor8.v)
- [xor8.vhd](xor8.vhd)

```sh
python3 examples/external-ip/check.py
```

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id EX-022 --tool-root OSS_CAD_SUITE
python3 examples/csharp-hdl/check.py --id EX-082 --tool-root OSS_CAD_SUITE
```
