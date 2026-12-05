#!/usr/bin/env python3
"""EX-100: ideal sampling identities; no analog solver or ADC execution."""
import math
if not __debug__:
    raise SystemExit('Run without -O so host assertions remain active')

# Exact integer phase residues: 900*n == -100*n modulo 1000.
for n in range(1000):
    assert (900*n) % 1000 == (-100*n) % 1000
# Independently calculated floating-point samples for ten example positions.
for n in range(10):
    low = math.cos(2 * math.pi * 100 * n / 1000)
    high = math.cos(2 * math.pi * 900 * n / 1000)
    assert abs(low - high) < 1e-12
# At half a sample interval the continuous inputs differ.
low_half = math.cos(2 * math.pi * 100 * 0.0005)
high_half = math.cos(2 * math.pi * 900 * 0.0005)
assert abs(low_half - 0.9510565162951535) < 1e-12
assert abs(high_half + 0.9510565162951535) < 1e-12
print('PASS: 1000 exact phase residues, ten samples, distinct half-interval values')
print('Ideal mathematical host calculation only; no ADC or continuous-time solver.')
