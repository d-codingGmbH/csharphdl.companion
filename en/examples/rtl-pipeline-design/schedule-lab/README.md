# EX-047 · Fixed issue spacing and reset

[Scheduled.cs](Scheduled.cs) admits a pair of five-bit operands every other cycle. Two edges later the output contains either their sum or twice their XOR. The receiver consumes every valid word. This fixed schedule complements the pipeline with backpressure in the main example.

Follow the [setup instructions](../../../README.md) through `dotnet build`. Open a terminal in this directory and run `python3 check.py`. Use `--dotnet` to select a different path to the .NET SDK.

[check.py](check.py) runs the circuit natively. Two hand-derived edge tables check ready and the old output just before each edge and the new output just afterwards. In the second run, reset prevents admission and discards a pending result. After two release edges the first open slot has shifted. Expect 140 values checked. A negative control then compiles a variant that reads the selector one register too early. At 125 ns it reports 11 instead of 22. These tables check specific sequences. The book explains the static check of all admissible issue states.
