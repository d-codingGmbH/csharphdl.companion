#!/usr/bin/env python3
"""Finite check of a fictional pipeline contract; not an HDL execution."""
from itertools import product

if not __debug__:
    raise SystemExit("Run without -O so assertions remain enabled")


def step(state, reset, valid, x):
    q, y, vq, vy = state
    if reset:
        return (0, 0, 0, 0)
    return ((x + 3) % 16 if valid else q,
            q ^ 15 if vq else y,
            valid, vq)


def oracle_step(pending, reset, valid, x):
    if reset:
        return None, None
    output = None if pending is None else 15 - pending
    next_pending = (x + 3) % 16 if valid else None
    return next_pending, output


stimuli = [(1, 0, 0), (0, 1, 14), (0, 1, 2), (0, 0, 0),
           (0, 1, 15), (1, 1, 3), (0, 1, 9), (0, 0, 0)]
expected = [(0, 0, 0, 0), (1, 0, 1, 0), (5, 14, 1, 1),
            (5, 10, 0, 1), (2, 10, 1, 0), (0, 0, 0, 0),
            (12, 0, 1, 0), (12, 3, 0, 1)]
state = (0, 0, 0, 0)
pending = None
observed = []
for action, wanted in zip(stimuli, expected):
    state = step(state, *action)
    pending, output = oracle_step(pending, *action)
    assert state == wanted
    assert bool(state[3]) == (output is not None)
    if output is not None:
        assert state[1] == output
        observed.append(output)
assert observed == [14, 10, 3]

# A common bad translation reads the newly computed q for y at edge 2.
wrong_y = ((2 + 3) % 16) ^ 15
assert wrong_y == 10 and wrong_y != expected[2][1]

actions = list(product((0, 1), (0, 1), (0, 2, 14, 15)))
count = 0
for sequence in product(actions, repeat=3):
    state = (0, 0, 0, 0)
    pending = None
    for action in sequence:
        state = step(state, *action)
        pending, output = oracle_step(pending, *action)
        assert bool(state[3]) == (output is not None)
        if output is not None:
            assert state[1] == output
    count += 1
assert count == 4096
print('PASS: 8-edge trace; 4096 three-edge sequences; immediate-forwarding counterexample')
print('Finite host model only; no HDL, EDA or physical timing execution')
