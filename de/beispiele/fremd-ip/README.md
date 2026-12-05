# EX-022 / EX-082 — Fremd-IP-Bindung, Fremd-IP und Integrationsgrenzen

[Beispielverzeichnis](../../BEISPIELE.md)

- [Hardware.cs](Hardware.cs)
- [pruefung.py](pruefung.py)
- [wrapper.pseudo](wrapper.pseudo)
- [xor8.v](xor8.v)
- [xor8.vhd](xor8.vhd)

```sh
python3 beispiele/fremd-ip/pruefung.py
```

## Hardwaretests

Im Hauptordner der deutschen Ausgabe nach dem NuGet-Restore ausführen.

```sh
python3 beispiele/csharp-hdl/check.py --id EX-022 --tool-root OSS_CAD_SUITE
python3 beispiele/csharp-hdl/check.py --id EX-082 --tool-root OSS_CAD_SUITE
```
