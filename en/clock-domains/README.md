# Two clocks, one job

These experiments accompany Chapters 3.9, 3.15 and 3.42. Before opening the tables, predict the worst CPU phase for a request at 105,550 ns. Explain which edge can first observe the new value.

## With pencil and Python

Run `python3 phases.py` here with Python 3.10 or later. The independent calculation searches for the next eligible edge in 1 ns increments. It needs no SDK installation. You can also open the three tables in a spreadsheet.

| File | Contents |
| --- | --- |
| [prediction.csv](prediction.csv) | Predictions from Professional analysis, one row per block |
| [rtl.csv](rtl.csv) | Times of completed statistics, request, CPU start, report and release from the combined RTL simulation |
| [faults.csv](faults.csv) | RTL fault cases. Fault 1 forces a DMA write failure at word 71. Fault 2 fails the report. |

Join the first two tables on `mode`, `phase_ns` and `block`. Mode `cpu` copies in software, `dma` uses one source and `ping` alternates two source banks. Each allows one outstanding transfer. Duration runs from `ready_ns` to `notice_ns`. A 1 in `deadline_met` means at most 15,000 ns elapsed. At phases 30 and 31 ns the first DMA reports must arrive at 111,790 and 111,751 ns respectively. The three designs meet 0, 120 and 120 deadlines.

As a negative test, duplicate a row for the second block or change a timestamp by 40 ns in a copy. The checker must catch the error. It does not run a fresh RTL simulation. The CSV records digital simulation times, not measurements on a board.

## With C# HDL

Both projects use .NET 10 and the Community 1.2.0 packages. Run the following commands in this directory. Choose a new output directory each time you run the second project.

```sh
dotnet run --project Operands
dotnet run --project Transfer -- archives
python3 phases.py --archives archives
```

[Operands](Operands/Hardware.cs) checks 14 observations. Steps 5, 7 and 9 return (3, 3), (5, 3) and (5, 5). Step 13 reads two different addresses and returns (5, 9). The zero register and forwarding logic are outside this memory component.

[Transfer](Transfer/Hardware.cs) passes a four-bit block identifier. The native simulation issues a request at 160 ns with an immediately available receiver. At phase 0 the report appears at 280 ns, at phase 5 it appears at 245 ns. In this short test the logical origin is 1 ns after initialization. The separate station [workload](Transfer/Program.cs) includes local service times. The program binds and reads back 120 exchange archives. Retained digests apply to the original source bytes including line endings.

The prediction table contains the results of Professional replay. You can check the arithmetic independently with Python. The model describes the handoff and assumed service times. The corresponding RTL observations come from the complete circuit including memory and processor.
