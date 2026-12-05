# LP-01 — Baseline RTL and an independent host check

The file `baseline.pseudo` gives a language-neutral RTL sketch for the E0 architecture contract in `architecture.md`. The sketch describes the state transitions. C# HDL syntax, operator widths, observation phases and synthesizability must be checked on the actual hardware description. The separate `check.py` program runs a Python host model. Its results describe this model only. The C# HDL design and its native tests have their own entry points in the example collection.

The contract assumes eight-bit binary data, a shared rising edge and synchronous reset. `pending` is the valid bit for the single entry. Both transfers depend on values **before** the edge and are suppressed during reset. An empty buffer has no combinational bypass. If the receiver accepts the old output while the buffer accepts a new input, the receiver takes the old word and the buffer then holds the inverted new word as valid. During a stall, the valid output word and `pending` retain their values. Reset clears the valid bit and holds the data register. Connected components must agree on how to abort pending transactions. Power-up state is unspecified before the first effective reset.

The host check compares independently modeled operations on a single-entry queue with a separate state-transition model. For every combination of `pending`, reset, `in_valid`, `out_ready` and the two eight-bit data words, it compares pre-edge outputs, transfer events and next state. This gives 1,048,576 binary single-step comparisons. An additional six-edge trace has explicit expected values. It covers reset with a full buffer, acceptance into an empty buffer, two stalled edges, simultaneous input and output, and delivery of the second word. The expected output is `ED` followed by `CB`, from `12 XOR FF` and `34 XOR FF`.

Run the following commands in this directory with Python 3.

```sh
python3 check.py
python3 check.py --inject-fault
```

The first command should print `PASS: 1048576 binary transitions and 6 trace edges; host model only` and exit with code 0. The second injects an overwrite during a stall. When the old output is `ED` and the unaccepted input is `34`, the faulty model replaces `ED` with `CB`. The comparison reports `FAIL` and exits with code 1. The argument parser rejects any other argument.

The exhaustive single-step result applies to the two host models over the specified binary domain. X/Z behavior, simulator time, physical timing, reset release, CDC/RDC, target mapping and FPGA operation each require checks at the corresponding level. A C# HDL test identifies the API, time and observation contract and records the actual result.
