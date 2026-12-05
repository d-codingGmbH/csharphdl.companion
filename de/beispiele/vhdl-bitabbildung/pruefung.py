#!/usr/bin/env python3
"""Binary bit-position experiment, not VHDL or HDL simulation."""

def reverse8(x):
    return int(f'{x:08b}'[::-1], 2)

for x in range(256):
    descending = {i: (x >> i) & 1 for i in range(8)}
    correct = [descending[7-i] for i in range(8)]
    wrong = [descending[i] for i in range(8)]
    assert int(''.join(map(str, correct)), 2) == x
    assert int(''.join(map(str, wrong)), 2) == reverse8(x)
    assert reverse8(reverse8(x)) == x
    assert reverse8(x ^ 0xff) == (reverse8(x) ^ 0xff)
assert reverse8(0x12) == 0x48
assert reverse8(0x01) == 0x80
assert (reverse8(0x01) ^ 0xff) == 0x7f
print('PASS: 256 binary vectors; exact mapping, reversal and XOR symmetry')
print('Host arithmetic only; no HDL execution, binding or multi-valued resolution.')
