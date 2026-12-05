#!/usr/bin/env python3
"""Finite exact-arithmetic teaching check; no ADC, HDL or analog solver executed."""
from decimal import Decimal, ROUND_FLOOR

D = Decimal
STEP = D('0.01')
# Independent table: (input V, expected code, reconstructed V, signed error V).
VECTORS = [
    ('-0.01', 0, '0.005', '0.015'),
    ('0', 0, '0.005', '0.005'),
    ('0.009999', 0, '0.005', '-0.004999'),
    ('0.01', 1, '0.015', '0.005'),
    ('0.019', 1, '0.015', '-0.004'),
    ('1.008', 100, '1.005', '-0.003'),
    ('2.549999', 254, '2.545', '-0.004999'),
    ('2.55', 255, '2.555', '0.005'),
    ('2.56', 255, '2.555', '-0.005'),
    ('2.57', 255, '2.555', '-0.015'),
]

def quantize(x, faulty=False):
    raw = int((x / STEP).to_integral_value(rounding=ROUND_FLOOR))
    code = max(0, min(255, raw))
    # Wrong reconstruction deliberately uses the lower edge rather than midpoint.
    reconstruction = (D(code) + (D(0) if faulty else D('0.5'))) * STEP
    return code, reconstruction, reconstruction - x

def classify(measured, target, tolerance, uncertainty):
    delta = abs(measured - target)
    lower = max(D(0), delta - uncertainty)
    upper = delta + uncertainty
    if upper <= tolerance:
        return lower, upper, 'pass'
    if lower > tolerance:
        return lower, upper, 'fail'
    return lower, upper, 'inconclusive'

for xs, code, rec, error in VECTORS:
    x = D(xs)
    actual = quantize(x)
    expected = code, D(rec), D(error)
    if actual != expected:
        raise SystemExit(f'input {xs}: {actual} != {expected}')
    if D(0) <= x <= D('2.56') and abs(actual[2]) > D('0.005'):
        raise SystemExit(f'error bound failed at {xs}')

# At each bin's left edge and right-hand limit, the midpoint formula has a
# maximum absolute error of half a step. These checks validate the 256 specified
# left edges and bin midpoints; the proof for all real inputs is in the chapter.
for code in range(256):
    for x, error in ((D(code) * STEP, D('0.005')),
                     ((D(code) + D('0.5')) * STEP, D(0))):
        got = quantize(x)
        if got != (code, (D(code) + D('0.5')) * STEP, error):
            raise SystemExit(f'bin {code}: edge/midpoint failed at {x}')

cases = [('1.007','0.001','0.003','pass'),
         ('1.011','0.005','0.007','fail'),
         ('1.009','0.003','0.005','inconclusive')]
for measured, lo, hi, label in cases:
    got = classify(D(measured), D('1.005'), D('0.004'), D('0.001'))
    expected = D(lo), D(hi), label
    if got != expected:
        raise SystemExit(f'uncertainty case {measured}: {got} != {expected}')

if quantize(D(0), faulty=True) == quantize(D(0)):
    raise SystemExit('lower-edge reconstruction mutation was not detected')
print('PASS: EX-098 exact vectors and 256 bin edges/midpoints; tolerance classification')
print('expected defect detected: lower-edge reconstruction at 0 V gives 0 V, not 0.005 V')
print('finite host calculations only; no real ADC, HDL, or analog solver')
