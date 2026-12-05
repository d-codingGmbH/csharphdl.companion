#!/usr/bin/env python3
"""Check a binary EX-008 host reference; this is not an HDL simulation."""

import argparse
from itertools import product


def reference(state, reset, req, finish, ack, *, wrong_ack=False):
    ready = int(state == 0)
    valid = int(state == 2)
    if reset:
        following = 0
    elif state == 0:
        following = 1 if req else 0
    elif state == 1:
        following = (0 if wrong_ack and ack else 2) if finish else 1
    elif state == 2:
        following = 0 if ack else 2
    else:
        following = 0
    return following, ready, valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", action="store_true")
    args = parser.parse_args()
    if args.inject_fault:
        actual, _, _ = reference(1, 0, 0, 1, 1, wrong_ack=True)
        if actual != 2:
            print(f"FAIL: BUSY + finish + ack produced {actual}, expected DONE (2)")
            return 1
        raise AssertionError("injected acknowledgement error was not detected")

    # Column pairs select the independently specified next state for each relevant input.
    next_by_state = ((0, 1), (1, 2), (2, 0), (0, 0))
    outputs = ((1, 0), (0, 0), (0, 1), (0, 0))
    cases = 0
    for state, reset, req, finish, ack in product(range(4), range(2), range(2), range(2), range(2)):
        relevant = (req, finish, ack, 0)[state]
        expected_next = 0 if reset else next_by_state[state][relevant]
        expected = (expected_next, *outputs[state])
        actual = reference(state, reset, req, finish, ack)
        if actual != expected:
            raise AssertionError((state, reset, req, finish, ack, actual, expected))
        cases += 1
    print(f"PASS: {cases} state/input cases; host reference only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
