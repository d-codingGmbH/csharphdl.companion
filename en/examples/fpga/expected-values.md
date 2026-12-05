# EX-019 — Checking a fictional FPGA board profile

The exercise plans how the eight-bit LP-01 measurement station could be mapped to a **fictional** board. The teaching profile in `board-profile.json` uses its own format. The host check in `check.py` examines its structure and symbolic pin assignments. The possible hardware tests in `boardtest.pseudo` are a plan only. The exercise performs no FPGA synthesis, programming or on-board test.

## Profile and interface contract

The `demo-fpga-100mhz` profile assumes a 100 MHz clock, a 10 ns period and 3.3 V I/O. It uses `LVCMOS33` as an example I/O standard. The device and package are unspecified. The standard's name and the stated voltage do not establish that the real device, bank, power supply or peer supports them. Symbolic pins such as `PIN_CLK` have **no package-pin assignments** and must not be used as if they were physical pin locations.

Directions are relative to the FPGA. The full list contains 22 individual connections.

| LP-01 signal | Direction | Symbolic pins |
| --- | --- | --- |
| `clock`, `reset` | Input | `PIN_CLK`, `PIN_RESET` |
| `in_valid`, `in_data[0..7]` | Input | `PIN_IN_VALID`, `PIN_IN_DATA_0` through `PIN_IN_DATA_7` |
| `in_ready` | Output | `PIN_IN_READY` |
| `out_valid`, `out_data[0..7]` | Output | `PIN_OUT_VALID`, `PIN_OUT_DATA_0` through `PIN_OUT_DATA_7` |
| `out_ready` | Input | `PIN_OUT_READY` |

The teaching profile assumes a common rising clock edge and synchronous, active-high reset. An input transfer occurs at an edge when `reset=0 && in_valid=1 && in_ready=1`. An output transfer requires `reset=0 && out_valid=1 && out_ready=1`. Reset cancels a pending result and no transfer counts on that edge. Sender and receiver must coordinate the cancellation because LP-01 has no separate cancellation signal. The word on `out_data` is valid only when `out_valid=1`. It stays stable while an output is pending and `out_ready=0`. The sender holds an unaccepted input word and `in_valid` stable unless reset cancels the offer.

The equation `in_ready = !pending || out_ready` creates a combinational path from the downstream peer, through the `out_ready` input, to the `in_ready` output. The sender must not derive `in_valid` combinationally from `in_ready`. Under this profile the receiver must not derive `out_ready` combinationally from `in_valid` or `in_ready`. These rules prevent the specified combinational loops in the connected system. The minimum and maximum external input and output delays are explicitly `null`. Establishing I/O timing requires actual peers, reference clocks and external delays. The clock period alone is insufficient to constrain the ready path.

A mechanical push button, an external oscillator or another clock domain need not satisfy the assumption of synchronous peers. A real design may require debouncing, a suitable CDC scheme and a specific reset assertion and release contract. A single synchronizing stage alone cannot establish CDC correctness. Electrical compatibility, supply voltage, pin bank and applicable timing constraints must be checked against the actual device and board.

## Planned functional test

The pseudocode tests assume synchronous stimulus and observation facilities appropriate to the target profile. They specify the expected behavior to check on a board.

1. Hold reset across an active edge. After that edge `out_valid=0`, and the reset edge counts no transfer.
2. After reset, offer `0x12` and let the input accept it. With backpressure asserted (`out_ready=0`), the valid result `0xED` must remain stable. Once the receiver is ready, it should accept the result exactly once. The earliest possible output transfer occurs on an edge after the one that accepted the input.
3. Assert reset while a result is pending and the receiver is ready. The reset edge counts no transfer, the buffer is then empty and the planned peer contract treats this as cancellation.

Document the observation phases, actual stimuli and timing requirements, versions, measurements and target setup for a real test. Static timing analysis and electrical compatibility need separate checks even after a successful functional test.

## Host check and injected faults

Use Python 3.9 or later. Run these commands from the edition root.

```sh
python3 examples/fpga/check.py
python3 examples/fpga/check.py --inject-fault duplicate-pin
python3 examples/fpga/check.py --inject-fault missing-port
python3 examples/fpga/check.py --inject-fault wrong-direction
```

| Case | Independently expected finding | Exit code |
| --- | --- | --- |
| Unmodified profile | `PASS: EX-019 fictional profile inventory matches; host check only` | 0 |
| `duplicate-pin` | Two assignments to `PIN_IN_DATA_0` and an incorrect symbolic pin for `in_data[1]`. | 1 |
| `missing-port` | `missing signal: out_ready` | 1 |
| `wrong-direction` | `direction mismatch: in_ready` | 1 |

The fault variants modify the loaded profile in memory. The host check compares metadata and the complete, separately specified port list. It detects duplicate signals and pins and checks directions and symbolic names. Some faults lie outside its scope, including violations that require a vendor tool to check device constraints or package pins. A pass establishes neither a supported bank configuration nor timing closure, synthesis, programming or board operation.
