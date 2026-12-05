#!/usr/bin/env python3
"""Check EX-009 independent host models; never executes pseudocode or HDL."""

import argparse
from itertools import product


def invert(width, value, *, fixed_mask=False):
    if not 1 <= width <= 32 or not 0 <= value < 2 ** width:
        raise ValueError("width or value outside the EX-009 binary contract")
    mask = 0xFF if fixed_mask else (1 << width) - 1
    return value ^ mask


def buffer_step(pending, data, reset, valid, word, ready, *, fault=None):
    input_ready = not pending or ready
    take_in = bool(valid and input_ready and not reset)
    take_out = bool(pending and ready and not reset)
    if fault == "reset":
        # Wrong: externally visible signals count as transfers despite reset.
        take_in = bool(valid and input_ready)
        take_out = bool(pending and ready)
    if reset:
        next_pending, next_data = False, data
    elif fault == "stall" and pending and not ready and valid:
        next_pending, next_data = True, word ^ 0xFF
    elif take_in:
        next_pending, next_data = True, word ^ 0xFF
    elif take_out:
        next_pending, next_data = False, data
    else:
        next_pending, next_data = bool(pending), data
    if fault == "replace" and take_in and take_out:
        # Wrong: the outgoing transfer clears the newly accepted entry.
        next_pending = False
    return take_in, take_out, next_pending, next_data


def check(name, actual, expected):
    if actual != expected:
        raise AssertionError(f"{name}: actual={actual!r}, expected={expected!r}")


def fault_case(name):
    if name == "width":
        check("12-bit fixed mask", invert(12, 0x012, fixed_mask=True), 0xFED)
    elif name == "stall":
        check("stall overwrite", buffer_step(1, 0xED, 0, 1, 0x34, 0, fault=name),
              (False, False, True, 0xED))
    elif name == "reset":
        check("reset transfer", buffer_step(1, 0xED, 1, 1, 0x34, 1, fault=name),
              (False, False, False, 0xED))
    elif name == "replace":
        check("simultaneous replacement", buffer_step(1, 0xED, 0, 1, 0x34, 1, fault=name),
              (True, True, True, 0xCB))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", choices=("width", "stall", "reset", "replace"))
    args = parser.parse_args()
    if args.inject_fault:
        try:
            fault_case(args.inject_fault)
        except AssertionError as error:
            print(f"FAIL: injected {args.inject_fault} defect detected: {error}")
            return 1
        raise AssertionError("injected defect escaped detection")

    # Independent mathematical oracle: the W-bit complement is (2^W - 1) - x.
    width_cases = 0
    for width in range(1, 17):
        for value in range(1 << width):
            check((width, value), invert(width, value), (2 ** width - 1) - value)
            width_cases += 1
    for width in (17, 24, 32):
        for value in (0, 1, (1 << width) - 2, (1 << width) - 1):
            check((width, value), invert(width, value), (2 ** width - 1) - value)
            width_cases += 1
    for width in (0, 33):
        try:
            invert(width, 0)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid width accepted: {width}")
    check("fixed-mask W=1 counterexample", invert(1, 0, fixed_mask=True), 255)

    # Derive queue occupancy and transitions independently of the candidate.
    buffer_cases = 0
    for pending, reset, valid, ready, data, word in product(
            range(2), range(2), range(2), range(2), (0x00, 0xED, 0xFF), (0x00, 0x34, 0xFF)):
        queue = [data] if pending else []
        ai = bool(not reset and valid and (len(queue) == 0 or ready))
        ao = bool(not reset and queue and ready)
        if reset:
            queue.clear()
        else:
            if ao:
                queue.pop(0)
            if ai:
                queue.append(255 - word)
        expected = (ai, ao, bool(queue), 255 - word if ai else data)
        check("buffer", buffer_step(pending, data, reset, valid, word, ready), expected)
        buffer_cases += 1
    for fault in ("width", "stall", "reset", "replace"):
        try:
            fault_case(fault)
        except AssertionError:
            continue
        raise AssertionError(f"mutation escaped detection: {fault}")
    print(f"PASS: {width_cases} width values, 2 invalid widths, {buffer_cases} buffer steps, 4 detected mutations; host models only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
