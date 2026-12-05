#!/usr/bin/env python3
"""Finite binary host enumeration, not an HDL simulator or formal solver."""

import argparse
from itertools import product


BITS = (0, 1)
STATES = tuple(product(BITS, repeat=2))
INPUTS = tuple(product(BITS, repeat=4))  # reset, in_valid, in_data, out_ready
INITIAL = (0, 0)  # Explicit abstract start, no hardware power-up claim.


def specification(state, inputs):
    """Reference: transaction-queue formulation with reset priority."""
    pending, data = state
    reset, in_valid, in_data, out_ready = inputs
    queue = [data] if pending else []
    ready = int(not queue or out_ready)
    output = queue[0] if queue else None
    accepted = int(not reset and in_valid and ready)
    delivered = queue[0] if not reset and queue and out_ready else None
    next_data = data  # Register retained when no input is accepted.
    if reset:
        queue.clear()
    else:
        if delivered is not None:
            queue.pop(0)
        if accepted:
            next_data = 1 - in_data
            queue.append(next_data)
    return (ready, pending, output, accepted, delivered,
            (int(bool(queue)), next_data))


def candidate(state, inputs, faulty):
    """Register-oriented model; faulty variant overwrites during stall."""
    pending, data = state
    reset, in_valid, in_data, out_ready = inputs
    ready = int(not pending or out_ready)
    output = data if pending else None
    accepted = int(not reset and in_valid and ready)
    delivered = data if not reset and pending and out_ready else None
    if reset:
        next_state = (0, data)
    elif faulty and pending and not out_ready and in_valid:
        next_state = (1, 1 - in_data)
    elif accepted:
        next_state = (1, 1 - in_data)
    elif delivered is not None:
        next_state = (0, data)
    else:
        next_state = (pending, data)
    return ready, pending, output, accepted, delivered, next_state


def full_comparison(faulty):
    failures = []
    for state in STATES:
        for inputs in INPUTS:
            expected, actual = specification(state, inputs), candidate(state, inputs, faulty)
            if expected != actual:
                failures.append((state, inputs, expected, actual))
    return failures


def bounded_search(faulty, depth):
    # Enumerate all prefixes independently, shortest depth first.
    checked = failures = 0
    reachable = {INITIAL}
    first = None
    for length in range(1, depth + 1):
        for sequence in product(INPUTS, repeat=length):
            ref_state = dut_state = INITIAL
            prefix_failed = False
            rows = []
            for inputs in sequence:
                expected = specification(ref_state, inputs)
                actual = candidate(dut_state, inputs, faulty)
                rows.append((ref_state, dut_state, inputs, expected, actual))
                prefix_failed |= expected != actual
                ref_state, dut_state = expected[-1], actual[-1]
                reachable.add(ref_state)
            checked += 1
            if prefix_failed:
                failures += 1
                if first is None:
                    first = rows
    return checked, failures, reachable, first


def print_witness(rows):
    for number, (ref, dut, inputs, expected, actual) in enumerate(rows):
        print(f'  edge {number}: ref_state={ref}, candidate_state={dut}, inputs={inputs}, '
              f'ref_next={expected[-1]}, candidate_next={actual[-1]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inject-fault', choices=('stall',))
    parser.add_argument('--bounded-only', action='store_true')
    parser.add_argument('--depth', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    faulty = bool(args.inject_fault)
    if not args.bounded_only:
        differences = full_comparison(faulty)
        print(f'exhaustive: states=4 inputs=16 transitions=64 differences={len(differences)}')
        if differences:
            state, inputs, expected, actual = differences[0]
            print(f'  first: state={state}, inputs={inputs}, '
                  f'ref_next={expected[-1]}, candidate_next={actual[-1]}')
    else:
        differences = []
    checked, failures, reachable, first = bounded_search(faulty, args.depth)
    print(f'bounded: depth={args.depth} prefixes={checked} reachable_states={len(reachable)} '
          f'differing_prefixes={failures}')
    if first:
        print('  shortest counterexample:')
        print_witness(first)
    if differences or failures:
        print('FAIL: counterexample found; finite Python host models only')
        return 1
    print('PASS: compared cases only; bounded result is not an unbounded proof')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
