# EX-015 / EX-029 / EX-053 / EX-054 / EX-089 / LP-01 — Messwertstation als Lehrprojekt, Ready-Valid-Protokollbaustein, Architektur und RTL der Messwertstation, Transferspuren der Messwertstation, Drei Migrationswege, Regression der Messwertstation

[Beispielverzeichnis](../../BEISPIELE.md)

- [Hardware.cs](Hardware.cs)
- [basis-soll.md](basis-soll.md)
- [basis.pseudo](basis.pseudo)
- [konzept.md](konzept.md)
- [pruefung.py](pruefung.py)
- [regression.pseudo](regression.pseudo)
- [regression.py](regression.py)
- [verifikation.md](verifikation.md)
- [zusatzfaelle.py](zusatzfaelle.py)

```sh
python3 beispiele/lehrprojekt/pruefung.py
```

## Hardwaretests

Im Hauptordner der deutschen Ausgabe nach dem NuGet-Restore ausführen.

```sh
python3 beispiele/csharp-hdl/check.py --id LP-01
python3 beispiele/csharp-hdl/check.py --id EX-029
python3 beispiele/csharp-hdl/check.py --id EX-053
python3 beispiele/csharp-hdl/check.py --id EX-054
python3 beispiele/csharp-hdl/check.py --id EX-089
```
