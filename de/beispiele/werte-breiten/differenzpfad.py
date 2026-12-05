#!/usr/bin/env python3
"""EX-040 difference path: exhaustive binary host check, not HDL execution."""

from pruefung import arithmetic, sign_extend, signed


def difference_path(x_bits: int, y_bits: int) -> int:
    """Sign-extend each 4-bit input to 5 bits before five-bit subtraction."""
    x_wide = sign_extend(x_bits, 4, 5)
    y_wide = sign_extend(y_bits, 4, 5)
    return arithmetic(x_wide, y_wide, 5, subtract=True)


def main() -> None:
    examples = (
        (7, -8, 15, 0b01111),
        (-8, 7, -15, 0b10001),
        (-2, 3, -5, 0b11011),
        (-8, -8, 0, 0b00000),
    )
    for x, y, expected, bits in examples:
        observed = difference_path(x % 16, y % 16)
        assert observed == bits and signed(observed, 5) == expected, (x, y)

    count = 0
    for x in range(-8, 8):
        for y in range(-8, 8):
            observed = difference_path(x % 16, y % 16)
            # Independent integer reference; no bit-wise implementation of the model.
            expected = x - y
            assert -15 <= expected <= 15
            assert signed(observed, 5) == expected, (x, y, observed, expected)
            assert observed == expected % 32, (x, y, observed, expected)
            count += 1
    assert count == 256

    # Deliberately wrong: subtract at four bits, sign-extend the wrapped result.
    narrow_result = arithmetic(0b0111, 0b1000, 4, subtract=True)
    late_result = sign_extend(narrow_result, 4, 5)
    assert narrow_result == 0b1111 and late_result == 0b11111
    assert signed(late_result, 5) == -1
    assert signed(difference_path(0b0111, 0b1000), 5) == 15
    print('PASS: 256 signed four-bit input pairs: extend each to five bits, '
          'subtract, and compare with integer x-y.')
    print('PASS: boundaries 7-(-8)=15, -8-7=-15, -2-3=-5 and -8-(-8)=0.')
    print('PASS: deliberately narrow subtraction then late extension gives '
          '11111 = -1 instead of 01111 = 15.')
    print('Host check only; no C# HDL, X/Z, timing or hardware run.')


if __name__ == '__main__':
    main()
