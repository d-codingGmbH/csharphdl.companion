# EX-023 · Migrating a FIFO and binding VHDL IP

Two experiments answer different questions. The ring FIFO compares a VHDL-2008 reference with an editable C# HDL description. The second experiment leaves a register in its original VHDL library and checks its connection between a native driver and a native observer.

## Running the lab

Restore the Community packages with NuGet as described in the [English edition setup](../../../README.md). You need Python 3.10 or later, .NET SDK 10 and GHDL with VHDL-2008 support. Run the commands in this directory. The optional `DOTNET` and `GHDL` environment variables select the executables. The checks build and simulate in temporary directories.

```sh
python3 check.py
python3 ip.py
```

All four geometries and both binding cases should pass. To check the VHDL reference alone, run `python3 check.py --ghdl-only`. The two negative controls should each exit with a nonzero status.

```sh
python3 check.py --negative
python3 ip.py --wrong-architecture
```

## One FIFO definition, four bindings

[fifo.vhd](fifo.vhd) defines a parameterized ring buffer. A generate loop creates exactly one clocked writer per storage slot. The accompanying [C# HDL definition](Fifo.cs) uses a RAM with a registered read output. The lab starts from these two descriptions. [check.py](check.py) creates a closed C# root for each pairing of W=5 or 8 and D=2 or 4. [Host.cs](Host.cs) compiles it with the shared book driver, runs it natively and exports the new model. GHDL simulates the reference and each VHDL export. For the second pass, a temporary working copy inverts bit 0 of each stored word with `Hw.Read(Data) ^ Hw.U<W>(1)`.

* A rising edge accepts requests. Reset takes priority and empties the FIFO. A removal from an empty queue is ignored, as is insertion into a full queue without a simultaneous removal. The lab checks the read output on every successful removal.
* A full ring accepts a simultaneous removal and insertion. Both addresses select the same slot, which must return the old word. The count remains D. When the ring is empty and both requests arrive, only the insertion is accepted.
* The expected values come from a queue independent of RAMs, ring pointers or collision modes. For W=5, D=2, fill the queue with 16 and 17. An additional insertion of 7 has no effect. Removing one word while inserting 5, then removing twice, yields 16, 17, 5. With the write-data edit the results become 17, 16, 4. The first negative control keeps the original expectations and reports expected 16, observed 17 at the first returned word.

## Running an unchanged VHDL architecture

[mask_pkg.vhd](mask_pkg.vhd) defines XOR masking in `legacy`. [masked_reg.vhd](masked_reg.vhd) defines the entity and its two architectures in `model_lib`. [ip.py](ip.py) binds the width, mask and architecture `model_lib.masked_reg(rtl)` and runs the following feed-forward experiment. A native C# HDL module supplies input words. GHDL clocks the IP and records the raw nine-state output before the first edge and after each capture. A fresh native observer processes the sequence projected to four-state words. [Boundary.cs](Boundary.cs) drives the native instances.

| W, BIAS | Input words (decimal) | Output words (decimal) | Startup VHDL / native |
| --- | --- | --- | --- |
| 5, 5 | 0, 16, 31 | 5, 21, 26 | `UUUUU` / `XXXXX` |
| 8, 3 | 0, 128, 255 | 3, 131, 252 | `UUUUUUUU` / `XXXXXXXX` |

The values are the input word XOR the bound mask. This experiment admits only the raw symbols it expects to encounter, `U`, `0` and `1`. It checks the raw word and its projection separately. The `bypass` architecture has the same types and simply passes the word through. The second negative control binds it successfully and, at five bits, finds 0 instead of 5 on the first captured word.
