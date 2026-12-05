#!/usr/bin/env python3
"""EX-022: bounded host-model checks; does not execute either HDL source."""
import argparse

# Each row: reset, input valid, input byte, output ready,
# expected ready, valid, visible output (None if invalid), accepted input/output.
TRACE = (
    (0, 1, 0x12, 0, 1, 0, None, 1, 0),
    (0, 1, 0x34, 0, 0, 1, 0xED, 0, 0),
    (0, 1, 0x34, 1, 1, 1, 0xED, 1, 1),
    (0, 0, 0x00, 1, 1, 1, 0xCB, 0, 1),
    (0, 1, 0xA5, 0, 1, 0, None, 1, 0),
    (1, 1, 0x45, 1, 1, 1, 0x5A, 0, 0),
    (0, 0, 0x00, 1, 1, 0, None, 0, 0),
)


def vhdl_host(x, mask):
    # Bit-by-bit transcription of the intended binary vector relation.
    return sum((((x >> i) & 1) ^ ((mask >> i) & 1)) << i for i in range(8))


def verilog_host(x, mask):
    # Integer transcription, confined to the eight-bit contract.
    return (x ^ mask) & 0xFF


def check(route, fault):
    transform = vhdl_host if route == "vhdl" else verilog_host
    pending, data = 0, 0  # assumed empty for this trace, not an HDL initial state
    mask = 0x0F if fault == "mask" else 0xFF
    for edge, row in enumerate(TRACE):
        reset, iv, incoming, ready, er, ev, ed, ein, eout = row
        in_ready = int(not pending or ready)
        out_valid = pending
        visible = data if pending else None
        take_in = int(not reset and iv and in_ready)
        take_out = int(not reset and out_valid and ready)
        actual = (in_ready, out_valid, visible, take_in, take_out)
        expected = (er, ev, ed, ein, eout)
        if actual != expected:
            print(f"FAIL: {route} edge {edge}: expected {expected}, got {actual}; host model only")
            return False
        if reset:
            pending = 0
        elif take_in:
            pending, data = 1, transform(incoming, mask)
        elif take_out:
            pending = 0
        elif fault == "stall" and pending and iv and not ready:
            data = transform(incoming, mask)  # incorrect overwrite while stalled
    # Independent arithmetic oracle for the intended complement of every byte.
    for value in range(256):
        actual = transform(value, mask)
        if actual != 255 - value:
            print(f"FAIL: {route} byte {value:02X}: expected {255-value:02X}, got {actual:02X}; host model only")
            return False
    print(f"PASS: {route} 7 edges and 256 byte values; host model only")
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--route", choices=("vhdl", "verilog", "both"), default="both")
    parser.add_argument("--inject-fault", choices=("mask", "stall"))
    args = parser.parse_args()
    routes = ("vhdl", "verilog") if args.route == "both" else (args.route,)
    results = [check(route, args.inject_fault) for route in routes]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
