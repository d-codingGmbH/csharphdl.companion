# EX-120 / EX-126 / EX-128 / LP-02 — RV32I-Lehrkern, LP-02 und LP-01 über MMIO, LP-02-Programm und Systemspur, RV32I-Steuerwerk und Flankenspuren

[Beispielverzeichnis](../../BEISPIELE.md)

- [Controller.cs](Controller.cs)
- [Core.cs](Core.cs)
- [Execution.cs](Execution.cs)
- [Hardware.cs](Hardware.cs)
- [InstructionControl.cs](InstructionControl.cs)
- [MemoryAccess.cs](MemoryAccess.cs)
- [SystemBus.cs](SystemBus.cs)
- [bus_checks.py](bus_checks.py)
- [check.py](check.py)
- [global.json](global.json)
- [mutations.py](mutations.py)
- [ports.json](ports.json)
- [programs.py](programs.py)
- [reference.py](reference.py)
- [sources.json](sources.json)
- [transport.py](transport.py)
- [verify.py](verify.py)

## Hardwaretests

Im Hauptordner der deutschen Ausgabe nach dem NuGet-Restore ausführen.

```sh
python3 beispiele/csharp-hdl/check.py --id EX-120
python3 beispiele/csharp-hdl/check.py --id EX-126
python3 beispiele/csharp-hdl/check.py --id EX-128
```
