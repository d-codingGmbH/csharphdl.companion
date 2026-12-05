# EX-028 — Synchronous RAM, ROM and read/write collisions

The small digital Python host models and the **pseudocode sketch** in EX-028 define a memory contract for the exercises. The table specifies expected outputs and stored words independently of the model functions. A device's actual memory primitive and its synthesis mapping need separate verification.

## RAM model

The RAM holds four eight-bit words and has one read port, one write port and a shared clock. A write replaces an entire byte. There are no byte masks. Before the first edge, the hexadecimal memory contents are `[12, 34, 56, 78]` and the output register holds `00`. These initial conditions belong to the model. A device needs an explicit power-up or initialization contract.

Each active edge samples the enables, addresses and write data. The registered read output assumes its new value **after** the edge. A downstream register sampling that output at the same edge sees its previous value, so the latency calculation must include that additional stage. Disabling a read holds the output even during a write. If both ports access the same address, `read-first` returns the old stored word, `write-first` returns the new write data and `no-change` holds the previous output. For different addresses the read returns the old word at its address and the write updates the other address. These collision modes are model options. Check the actual ports and guarantees of the selected device before relying on one of them.

An enabled read or write address must lie in `0..3`. Enabled write data must lie in `0..255`. An invalid enabled address or write value raises `ValueError` and rejects the **whole** step before changing the output or memory. An address on a disabled port is ignored. This diagnostic is a convention of the model.

### Expected trace derived by hand

All table values are hexadecimal. Each collision mode starts independently from the initial state. `R` denotes an enabled read and `W` an enabled write. The outputs and memory contents shown are those after the corresponding edge.

| Step | Action | Read-first output | Write-first output | No-change output | Memory after edge |
| --- | --- | --- | --- | --- | --- |
| 1 | R0 | 12 | 12 | 12 | 12, 34, 56, 78 |
| 2 | R1 and W1=A5 | 34 | A5 | 12 | 12, A5, 56, 78 |
| 3 | R1 | A5 | A5 | A5 | 12, A5, 56, 78 |
| 4 | R0 and W2=9B | 12 | 12 | 12 | 12, A5, 9B, 78 |
| 5 | Read disabled and W3=E1 | 12 | 12 | 12 | 12, A5, 9B, E1 |
| 6 | R3 | E1 | E1 | E1 | 12, A5, 9B, E1 |

The checks then enable each port in turn with the invalid address `4` while also enabling the other port. Both attempts fail and leave the output and memory unchanged. After each table step the model checks all stored words as well as the output.

## ROM model

The ROM holds `[C3, 5A, 00, FF]` and its registered output starts at `00`. Reading R2 gives `00` and R3 gives `FF`. A disabled read holds `FF` even with address 4 on the port. An enabled read of address 4 raises `ValueError` and leaves the output unchanged. The ROM has the same registered read timing as the RAM. It has no write port.

## Running and interpreting the checks

Use Python 3 and the standard library. Run from the edition root.

```sh
python3 examples/memory/check.py
python3 examples/memory/check.py --fault read-first
```

The normal run checks the table entries, complete RAM contents and invalid addresses. It prints `PASS: EX-028 RAM and ROM contracts match; host models only` and exits with code 0. The mutation changes `read-first` so that a collision produces the new word rather than the old one. Step 2 reports `FAIL: RAM read-first collision 1` and the run exits with code 1. Unknown arguments give exit code 2.

Each memory holds $4 \times 8 = 32$ payload bits. Mapping these bits to registers, block RAM or a macro, and determining area and electrical delay, requires a target, port and collision semantics, initialization rules, tool versions, constraints and measured or reported results. The host test checks the model without running synthesis, timing analysis or hardware measurements.

## Illustrative resource and timing comparison

The following example uses **assumed values**. For a register-based RAM of four eight-bit words, count 32 storage register bits and eight more bits for the registered read output, giving 40 bits in all. This count excludes the decoder, write enables, multiplexers, clock and reset networks and routing. A real device's mapping and area depend on the technology. A fixed-content ROM can have a different implementation and requires its own count.

For two hypothetical register-to-register paths, assume a simplified budget of 3.0 ns each. In each sum the terms are the launching register's clock-to-output delay, the combined data-path delay and the capturing register's setup time. Assume zero clock skew and zero uncertainty. The numbers are illustrative. They omit other requirements and paths and come from neither a measurement nor a library or STA report.

| Path under consideration | Assumed delay terms | Total | Budget minus total |
| --- | --- | --- | --- |
| Combinational read path | 2.0 + 1.5 + 0.5 ns | 4.0 ns | −1.0 ns |
| One subpath after adding a register stage | 1.0 + 1.0 + 0.5 ns | 2.5 ns | +0.5 ns |

The second value applies to **that individual subpath**. The other paths through the partitioned architecture, including the other subpath, need separate analysis. A positive slack on one subpath leaves whole-system timing closure undetermined. The additional register increases latency and changes the cycle contract. The two examples do not establish which memory architecture is faster or smaller in general.

The normal run checks these calculations in integer picoseconds against independent `(total, slack)` expectations of `(4000, -1000)` and `(2500, 500)`. To exercise the extra timing fault, run:

```sh
python3 examples/memory/check.py --fault timing
```

In the running check this changes the second path's assumed data-path delay to 1.8 ns. The result is `(3300, -300)` ps and disagrees with the expectation. The run reports `FAIL: illustrative registered partial path total and slack in ps` and exits with code 1. This fault tests arithmetic only.
