#!/usr/bin/env python3
"""EX-034: finite binary logic check; not C# HDL or timing verification."""
from itertools import product

# Independently tabulated one-indices in a,b,c order.
F_ONES = {1, 3, 5, 6, 7}
G_ONES = {0, 2, 3, 4, 6}

for a, b, c in product((0, 1), repeat=3):
    i = 4*a + 2*b + c
    f = c or (a and b)
    g = (not c) or ((not a) and b)
    if bool(f) != (i in F_ONES) or bool(g) != (i in G_ONES):
        raise AssertionError(('truth table', a, b, c))
    # Equivalent mux forms obtained by substitution, using a as selector.
    if bool(f) != bool((not a and c) or (a and (b or c))):
        raise AssertionError(('mux F', a, b, c))
    if bool(g) != bool((not a and ((not c) or b)) or (a and not c)):
        raise AssertionError(('mux G', a, b, c))
    h = (a and b) or ((not a) and c)
    if bool(h) != bool(h or (b and c)):
        raise AssertionError(('consensus', a, b, c))

for a, b, c, d in product((0, 1), repeat=4):
    j = (not b) and (not d)
    if bool(j) != (8*a + 4*b + 2*c + d in {0, 2, 8, 10}):
        raise AssertionError(('J', a, b, c, d))

print('EX-034: binary truth tables and equivalent forms checked; no timing or HDL run.')
