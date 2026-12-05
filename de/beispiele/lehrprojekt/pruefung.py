#!/usr/bin/env python3
"""Check an independent binary host model of LP-01, not the pseudocode or HDL."""

import argparse
from itertools import product


def candidate(pending, data, reset, in_valid, in_data, out_ready, *, fault=False):
    """Return pre-edge outputs, transfers and post-edge state of the host model."""
    in_ready = not pending or out_ready
    out_valid = pending
    out_data = data
    accept_in = not reset and in_valid and in_ready
    accept_out = not reset and out_valid and out_ready
    if reset:
        next_pending, next_data = False, data
    elif fault and pending and not out_ready and in_valid:
        # Deliberate defect: overwrite a still-unaccepted output during a stall.
        next_pending, next_data = True, in_data ^ 0xFF
    elif accept_in:
        next_pending, next_data = True, in_data ^ 0xFF
    elif accept_out:
        next_pending, next_data = False, data
    else:
        next_pending, next_data = pending, data
    return (in_ready, out_valid, out_data, accept_in, accept_out,
            next_pending, next_data)


def expected(pending, data, reset, in_valid, in_data, out_ready):
    """Derive the result from a one-entry queue and the E0 transfer contract."""
    queue = [data] if pending else []
    before_valid = bool(queue)
    before_ready = len(queue) == 0 or bool(out_ready)
    take_input = not reset and bool(in_valid) and before_ready
    take_output = not reset and before_valid and bool(out_ready)
    if reset:
        queue.clear()
    else:
        if take_output:
            queue.pop(0)
        if take_input:
            queue.append(255 - in_data)
    # The data register holds even when the queue is empty or reset clears it.
    following_data = 255 - in_data if take_input else data
    return (before_ready, before_valid, data, take_input, take_output,
            bool(queue), following_data)


def check_case(case, *, fault=False):
    actual = candidate(*case, fault=fault)
    want = expected(*case)
    if actual != want:
        raise AssertionError(f"case={case}: actual={actual}, expected={want}")


def check_trace():
    """Use literal, independently specified observations for the documented trace."""
    pending, data = True, 0xA5
    # reset, in_valid, in_data, out_ready, input transfer, output transfer,
    # transferred output or None, next pending, next data
    rows = (
        (1, 1, 0x80, 1, 0, 0, None, 0, 0xA5),
        (0, 1, 0x12, 0, 1, 0, None, 1, 0xED),
        (0, 1, 0x34, 0, 0, 0, None, 1, 0xED),
        (0, 1, 0x34, 0, 0, 0, None, 1, 0xED),
        (0, 1, 0x34, 1, 1, 1, 0xED, 1, 0xCB),
        (0, 0, 0x00, 1, 0, 1, 0xCB, 0, 0xCB),
    )
    for edge, (rst, valid, word, ready, ai, ao, output, np, nd) in enumerate(rows):
        result = candidate(pending, data, rst, valid, word, ready)
        _, _, out_data, actual_ai, actual_ao, pending, data = result
        actual = (actual_ai, actual_ao, out_data if actual_ao else None, pending, data)
        want = (bool(ai), bool(ao), output, bool(np), nd)
        if actual != want:
            raise AssertionError(f"edge={edge}: actual={actual}, expected={want}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", action="store_true",
                        help="demonstrate overwriting output while stalled")
    args = parser.parse_args()
    if args.inject_fault:
        try:
            check_case((1, 0xED, 0, 1, 0x34, 0), fault=True)
        except AssertionError as error:
            print(f"FAIL: injected stall overwrite detected: {error}")
            return 1
        raise AssertionError("injected stall overwrite was not detected")

    cases = 0
    for pending, reset, valid, ready, data, word in product(
            range(2), range(2), range(2), range(2), range(256), range(256)):
        check_case((pending, data, reset, valid, word, ready))
        cases += 1
    check_trace()
    print(f"PASS: {cases} binary transitions and 6 trace edges; host model only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
