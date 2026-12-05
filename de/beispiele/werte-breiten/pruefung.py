#!/usr/bin/env python3
"""EX-040: host-side bit arithmetic; no HDL simulator or tool run."""


def signed(bits: int, width: int) -> int:
    mask = (1 << width) - 1
    bits &= mask
    return bits - (1 << width) if bits & (1 << (width - 1)) else bits


def zero_extend(bits: int, src: int, dst: int) -> int:
    assert 0 < src <= dst and 0 <= bits < (1 << src)
    return bits


def sign_extend(bits: int, src: int, dst: int) -> int:
    assert 0 < src <= dst and 0 <= bits < (1 << src)
    return bits | (((1 << dst) - (1 << src)) if bits & (1 << (src - 1)) else 0)


def truncate(bits: int, src: int, dst: int) -> int:
    assert 0 < dst <= src and 0 <= bits < (1 << src)
    return bits & ((1 << dst) - 1)


def arithmetic(a: int, b: int, width: int, subtract: bool = False) -> int:
    mask = (1 << width) - 1
    return (a - b if subtract else a + b) & mask


def main() -> None:
    # Independent expected signed values for hexadecimal 0..F.
    signed_four = (0, 1, 2, 3, 4, 5, 6, 7,
                   -8, -7, -6, -5, -4, -3, -2, -1)
    for bits, expected in enumerate(signed_four):
        assert signed(bits, 4) == expected
    assert signed(0xf, 4) == -1 and 0xf == 15
    assert arithmetic(7, 1, 4) == 8 and signed(8, 4) == -8
    assert arithmetic(8, 1, 4, subtract=True) == 7 and signed(7, 4) == 7
    print('PASS: all 16 4-bit signed values; F = -1 signed / 15 unsigned; '
          '7+1 = -8 and -8-1 = 7 under modulo 16.')

    patterns = pairs = transitions = 0
    for src in range(1, 9):
        modulus = 2 ** src
        for bits in range(modulus):
            patterns += 1
            # Reference computed by integer quotient/remainder, independently of sign-bit test.
            expected_signed = (bits + modulus // 2) % modulus - modulus // 2
            assert signed(bits, src) == expected_signed
            for dst in range(1, 9):
                transitions += 1
                if dst >= src:
                    z = zero_extend(bits, src, dst)
                    s = sign_extend(bits, src, dst)
                    assert z == bits
                    assert s == expected_signed % (2 ** dst)
                    assert signed(s, dst) == expected_signed
                    assert truncate(z, dst, src) == bits
                    assert truncate(s, dst, src) == bits
                else:
                    assert truncate(bits, src, dst) == bits % (2 ** dst)
        for a in range(modulus):
            for b in range(modulus):
                pairs += 1
                assert arithmetic(a, b, src) == (a + b) % modulus
                assert arithmetic(a, b, src, subtract=True) == (a - b) % modulus
    print(f'PASS: {patterns} bit patterns, {transitions} width cases, '
          f'{pairs} operand pairs each for addition and subtraction (widths 1..8).')
    print('Only the stated host arithmetic is checked; no HDL simulator or tool run.')


if __name__ == '__main__':
    main()
