#!/usr/bin/env python3
"""Explicit one-bit four-value teaching table, not a Verilog simulator."""

VALUES = ('0', '1', 'X', 'Z')
EXPECTED = {'0': ('1', 1, 1), '1': ('0', 0, 0),
            'X': ('X', 0, None), 'Z': ('X', 0, None)}


def legacy(v):
    eq = '1' if v == '0' else ('0' if v == '1' else 'X')
    return eq, 1 if eq == '1' else 0


def target(v):
    if v not in ('0', '1'):
        return None  # adapter rejects; not an HDL output value
    return 1 if v == '0' else 0

for v in VALUES:
    eq, old_y = legacy(v)
    assert (eq, old_y, target(v)) == EXPECTED[v]
# Silently mapping X to zero chooses a different output from the legacy model.
assert legacy('X')[1] == 0 and target('0') == 1
print('PASS: four one-bit cases, binary agreement and rejected X/Z; collapse counterexample')
print('Host teaching table only; no HDL simulation, C# HDL API or physical claim.')
