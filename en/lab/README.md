# Data paths and system timing

For an independent calculation, run `python3 check.py` in this directory with Python 3.10 or later. It reads inputs and expectations directly from the three `cases.json` files and checks the schedules and the system clock comparison. This route needs no development environment and performs no hardware simulation.

| Chapter | Experiment | What to look for |
| --- | --- | --- |
| 1.24 | [Fields](Fields/Hardware.cs) | At offset 3 the single bit is still readable. The pair lacks a valid second position. |
| 1.38 | [schedule](check.py) | Change the number of memory cycles and trace execution and writeback. |
| 1.43 | [Reset](Reset/Hardware.cs) | Compare Busy and the response during a clear between edges and on the next write. |
| 1.54 | [Bytes](Bytes/Hardware.cs) | With mask 0101 redraw just the replaced bytes. |
| 2.37 | [check_system](check.py) | Time 60 cycles at the system limit and then at 50 MHz. |
| 2.45 | [check_system](check.py) | Interpret the four-bit pattern 1000 first as unsigned and then as signed. |

Native simulation needs the .NET SDK specified by the edition's global.json and the Community 1.2.0 packages. Open one of the three project directories and run `dotnet run`. These projects restore separately from the main solution. The shared [checker](Program.cs) compares every settled output with its row. Row 0 sets the initial state. Subsequent rows are spaced 10 ns apart. A mismatch reports the row, signal, expected value and actual value.

Start with the original files. Then change an expected value in a copy. Both checks should catch the error. Restore the original value before the next experiment.
