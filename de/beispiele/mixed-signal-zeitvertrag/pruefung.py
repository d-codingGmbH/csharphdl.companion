#!/usr/bin/env python3
"""EX-099: analytischer Hostvertrag; kein Analogsolver und kein HDL-Lauf."""
from fractions import Fraction

# Statisch von der Handrechnung: Zeit in ns, Reset, Abtastwert [V] oder None,
# gehaltene Spannung danach [V], Gültigkeit/Code vorher, Transfer,
# Gültigkeit/Code danach. Ein Code ist hexadezimal in der Dokumentation.
EXPECTED = [
    (0, 1, None, Fraction(0), 0, 0, None, 0, 0),
    (2, 0, Fraction(1, 16), Fraction(1, 16), 0, 0, None, 1, 1),
    (4, 0, Fraction(1, 8), Fraction(1, 8), 1, 1, 1, 1, 2),
    (6, 0, Fraction(3, 16), Fraction(3, 16), 1, 2, 2, 1, 3),
    (8, 0, Fraction(1, 4), Fraction(1, 4), 1, 3, 3, 1, 4),
    (10, 0, Fraction(5, 16), Fraction(5, 16), 1, 4, 4, 1, 5),
    (12, 0, Fraction(3, 8), Fraction(3, 8), 1, 5, 5, 1, 6),
]


def quantize(volts):
    # nearest 1/16 V, half-up, clamp to [0, 15]; exact rational arithmetic
    x = volts * 16 + Fraction(1, 2)
    return max(0, min(15, x.numerator // x.denominator))


def run(wrong_phase=False):
    valid, code, held = 0, 0, Fraction(0)
    rows = []
    for t in range(0, 13, 2):
        reset = int(t == 0)
        before_valid, before_code = valid, code
        if reset:
            sample, transfer = None, None
            valid, code, held = 0, 0, Fraction(0)
        else:
            sample = Fraction(t, 32)  # exact analytic ramp, volts
            transfer = before_code if before_valid else None
            held, valid, code = sample, 1, quantize(sample)
            if wrong_phase and before_valid:
                # Fault: consumes the newly computed code at the same edge.
                transfer = code
        rows.append((t, reset, sample, held, before_valid, before_code,
                     transfer, valid, code))
    return rows


def check(rows):
    if len(rows) != len(EXPECTED):
        raise AssertionError('trace length')
    for actual, expected in zip(rows, EXPECTED, strict=True):
        if actual != expected:
            raise AssertionError(f'Zeit {expected[0]} ns: {actual} != {expected}')


if __name__ == '__main__':
    rows = run()
    check(rows)
    try:
        check(run(wrong_phase=True))
    except AssertionError as exc:
        print('Fehlerfall erkannt:', exc)
    else:
        raise SystemExit('Phasenfehler blieb unentdeckt')
    for row in rows:
        print(row)
    print('PASS: EX-099; rationale Hostrechnung; kein Analogsolver oder HDL ausgeführt')
