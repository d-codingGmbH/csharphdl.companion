# EX-120 / EX-126 / EX-128 / LP-02 — RV32I teaching core, LP-02 and LP-01 via MMIO, LP-02 program and system trace, RV32I control and edge traces

[Example index](../../EXAMPLES.md)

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

## Hardware tests

Run from the root of the English edition after restoring the NuGet packages.

```sh
python3 examples/csharp-hdl/check.py --id EX-120
python3 examples/csharp-hdl/check.py --id EX-126
python3 examples/csharp-hdl/check.py --id EX-128
```
