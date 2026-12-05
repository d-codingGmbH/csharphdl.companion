# EX-027 · Read the domain boundary

A one-bit level is registered in the source domain and passes through two destination registers. [boundary.tcl](boundary.tcl) describes eight ports and two clock groups in a limited logical CDC/RDC exchange. Read the file as a description of the module boundary.

Run `python3 check.py` in this directory. [check.py](check.py) reads three command forms as data and compares directions, signal types, clocks, reset destinations and synchronization attributes with an independent port table. Three faulty variants assign the wrong output clock, omit a reset destination and declare the synchronized output combinational. Each must fail on the affected port.

In the book the first destination stage captures the level at 50 ns and the second at 64 ns. Physical reliability analysis additionally requires the implementation and cell characteristics.
