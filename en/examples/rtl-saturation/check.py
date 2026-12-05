#!/usr/bin/env python3
"""EX-048: independent host checks of a fictional 8-bit contract."""


def implementation(a: int, b: int, threshold: int) -> tuple[int, int, bool]:
    assert all(0 <= value <= 255 for value in (a, b, threshold))
    wide = a + b
    carry = (wide >> 8) & 1
    return (255 if carry else wide & 255), carry, a > threshold


def main() -> None:
    for a in range(256):
        for b in range(256):
            result, overflow, _ = implementation(a, b, 0)
            assert result == min(255, a + b)
            assert bool(overflow) == (a + b >= 256)
        for threshold in range(256):
            _, _, alarm = implementation(a, 0, threshold)
            assert alarm == (a - threshold > 0)
    assert implementation(250, 20, 240) == (255, 1, True)
    assert implementation(240, 15, 240) == (255, 0, False)
    # Faulty eight-bit addition loses the carry before saturation.
    assert ((250 + 20) & 255) == 14 and 14 != implementation(250, 20, 240)[0]
    # A mistaken >= predicate fails at equality.
    assert (240 >= 240) != implementation(240, 0, 240)[2]
    print('PASS: 65,536 input pairs for saturation and 65,536 comparator pairs.')
    print('PASS: narrowing-before-detection and >= at equality are detected.')
    print('Host arithmetic only; no HDL, synthesis, timing, or hardware run.')


if __name__ == '__main__':
    main()
