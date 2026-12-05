#!/usr/bin/env python3
"""Finite scan teaching model; no HDL, DFT insertion or equivalence tool."""
from itertools import product


def spec(q, rst, d):
    return (0, 0) if rst else d


def scan(q, rst, en, serial, d):
    return (0, 0) if rst else ((serial, q[0]) if en else d)

count = 0
for q0, q1, rst, d0, d1, serial in product((0, 1), repeat=6):
    q, d = (q0, q1), (d0, d1)
    assert scan(q, rst, 0, serial, d) == spec(q, rst, d)
    count += 1
assert count == 64
# Identical input other than scan_enable: ordinary equivalence does not cover test mode.
q, d = (0, 0), (0, 0)
assert spec(q, 0, d) == (0, 0) and scan(q, 0, 1, 1, d) == (1, 0)
# Two shift edges without reset, scan input sequence 1, then 0.
q = (0, 0)
out0 = q[1]; q = scan(q, 0, 1, 1, (0, 0))
out1 = q[1]; q = scan(q, 0, 1, 0, (0, 0))
assert (out0, out1, q) == (0, 0, (0, 1))
assert scan((1, 1), 1, 1, 1, (1, 1)) == (0, 0)
print('PASS: 64 one-edge normal-mode combinations; scan-mode witness and two-edge shift')
print('Host teaching model only; no DFT insertion, HDL execution or formal signoff.')
