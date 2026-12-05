#!/usr/bin/env python3
"""Check an explicitly defined teaching schedule, not a C# HDL simulator."""

import argparse


def teaching_edge(a, b, y):
    """Old values, simultaneous register commit, then one XOR update."""
    old = (a, b, y)
    a_next, b_next = 1, a
    registers = (a_next, b_next, y)
    stable = (a_next, b_next, a_next ^ b_next)
    return old, registers, stable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inject-fault', action='store_true')
    args = parser.parse_args()
    expected = (((0, 0, 0), (1, 0, 0), (1, 0, 1)),
                ((1, 0, 1), (1, 1, 1), (1, 1, 0)))
    state = (0, 0, 0)
    for time, want in zip((10, 20), expected):
        trace = teaching_edge(*state)
        if trace != want:
            print(f'FAIL: t={time}, actual={trace}, expected={want}')
            return 1
        if args.inject_fault and time == 10:
            early, stable = trace[1][2], want[2][2]
            if early != stable:
                print(f'FAIL: early observation y={early}, stable y={stable}')
                return 1
            raise AssertionError('early observation defect not detected')
        state = trace[-1]
    print('PASS: 2 edges, 6 observations; teaching host model only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
