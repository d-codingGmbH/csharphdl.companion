#!/usr/bin/env python3
"""Finite assumption/vacuity experiment; not formal verification or HDL."""
from itertools import product


def allowed(previous, current):
    v0, d0, r0, rst0 = previous
    v1, d1, r1, rst1 = current
    stalled = v0 and not r0 and not rst0
    return not (stalled and not rst1) or (v1 and d1 == d0)


def transfer(row):
    v, _, r, rst = row
    return bool(not rst and v and r)

rows = list(product((0, 1), repeat=4))
pairs = list(product(rows, repeat=2))
accepted = [p for p in pairs if allowed(*p)]
assert len(pairs) == 256 and len(accepted) == 244
broken = ((1, 0, 0, 0), (1, 1, 0, 0))
assert not allowed(*broken)
reset_abort = ((1, 0, 0, 0), (0, 1, 1, 1))
assert allowed(*reset_abort) and not transfer(reset_abort[1])
idle = ((0, 0, 1, 0), (0, 1, 1, 0))
assert allowed(*idle) and all(not transfer(row) for row in idle)
# Example implication for any binary data: if a transfer occurs, its offered
# value must equal itself. True on the idle trace, but never activated.
property_holds = all(not transfer(row) or row[1] == row[1] for row in idle)
assert property_holds and not any(transfer(row) for row in idle)
print('PASS: 244/256 permitted two-edge pairs, invalid stall change and reset abort detected')
print('Idle implication passes vacuously; transfer cover is false; host teaching model only')
