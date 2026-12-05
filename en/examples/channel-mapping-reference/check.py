#!/usr/bin/env python3
"""Finite host check of a fictional channel mapping, not HDL elaboration."""
from itertools import product
if not __debug__:
    raise SystemExit('Run without -O so host assertions remain active')


def pack(channels, width):
    if width < 1 or not channels or any(not 0 <= x < (1 << width) for x in channels):
        raise ValueError('invalid teaching profile')
    result = 0
    for index, word in enumerate(channels):
        for bit in range(width):
            result |= ((word >> bit) & 1) << (index * width + bit)
    return result

for a, b, c in product(range(16), repeat=3):
    expected = a + 16*b + 256*c  # independent weighted-position oracle
    assert pack((a,b,c), 4) == expected
    assert 0 <= expected < 4096
assert pack((1,10,5), 4) == 0x5a1
assert pack((5,10,1), 4) == 0x1a5
assert pack((1,10,1), 4) == pack((1,10,1)[::-1], 4)
for channels, width in (((),4), ((0,),0), ((16,),4)):
    try:
        pack(channels,width)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid profile was accepted')
print('PASS: 4096 ordered channel triples; boundary cases and reversal counterexample')
print('Finite host arithmetic only; no hardware elaboration, binding or API execution')
