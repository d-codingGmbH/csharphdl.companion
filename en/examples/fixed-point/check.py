#!/usr/bin/env python3
"""EX-035: Exhaustive host check of the mathematical teaching contract.

This validates a Python translation of the pseudocode, not C# HDL or hardware.
"""
from fractions import Fraction


def teaching_model(adc: int) -> int:
    if not 0 <= adc <= 1023:
        raise ValueError("ADC input outside the agreed range")
    numerator = 1056 * adc - 163680
    denominator = 1023
    lower = numerator // denominator  # Python // is mathematical floor here.
    remainder = numerator - lower * denominator
    if 2 * remainder < denominator:
        return lower
    if 2 * remainder > denominator:
        return lower + 1
    return lower if lower % 2 == 0 else lower + 1


def reference(adc: int) -> tuple[Fraction, int]:
    temperature = Fraction(66 * adc, 1023) - 10
    return temperature, round(16 * temperature)


def main() -> None:
    explicit = {0: -160, 155: 0, 310: 160, 512: 369, 1023: 896}
    values = []
    for adc in range(1024):
        temperature, expected = reference(adc)
        actual = teaching_model(adc)
        if actual != expected:
            raise AssertionError(f"a={adc}: actual {actual}, expected {expected}")
        if abs(Fraction(actual, 16) - temperature) > Fraction(1, 32):
            raise AssertionError(f"a={adc}: quantization error exceeds half step")
        if not -32768 <= actual <= 32767:
            raise AssertionError(f"a={adc}: result out of signed 16-bit range")
        values.append(actual)
    if any(values[i] > values[i + 1] for i in range(1023)):
        raise AssertionError("sensor conversion is not monotonically nondecreasing")
    if any(values[adc] != expected for adc, expected in explicit.items()):
        raise AssertionError("a worked example does not match")
    print(f"EX-035: 1024 input codes checked; raw range {min(values)}..{max(values)}")
    print("Exact rational reference, monotonicity, range and error bound: PASS")
    print("Scope: Python host arithmetic only; no C# HDL, synthesis or hardware run.")


if __name__ == "__main__":
    main()
