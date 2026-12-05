#!/usr/bin/env python3
"""EX-041: four-value teaching algebra, not an HDL or electrical simulation."""

from functools import reduce
from itertools import permutations, product

VALUES = ('0', '1', 'X', 'Z')
# Explicit reference matrices; rows and columns both follow VALUES.
EXPECTED_RESOLUTION = (
    ('0', 'X', 'X', '0'),
    ('X', '1', 'X', '1'),
    ('X', 'X', 'X', 'X'),
    ('0', '1', 'X', 'Z'),
)
EXPECTED_AND = (
    ('0', '0', '0', '0'),
    ('0', '1', 'X', 'X'),
    ('0', 'X', 'X', 'X'),
    ('0', 'X', 'X', 'X'),
)


def resolve(a: str, b: str) -> str:
    assert a in VALUES and b in VALUES
    if a == 'Z':
        return b
    if b == 'Z':
        return a
    if a == b and a in ('0', '1'):
        return a
    return 'X'


def and4(a: str, b: str) -> str:
    assert a in VALUES and b in VALUES
    if '0' in (a, b):
        return '0'
    if a == b == '1':
        return '1'
    return 'X'


def main() -> None:
    for i, a in enumerate(VALUES):
        for j, b in enumerate(VALUES):
            assert resolve(a, b) == EXPECTED_RESOLUTION[i][j], (a, b)
            assert and4(a, b) == EXPECTED_AND[i][j], (a, b)
            assert resolve(a, b) == resolve(b, a)
            assert and4(a, b) == and4(b, a)
    # All triples establish associativity for this particular resolution table.
    for a, b, c in product(VALUES, repeat=3):
        assert resolve(resolve(a, b), c) == resolve(a, resolve(b, c))
    sequences = 0
    for count in range(5):
        for drivers in product(VALUES, repeat=count):
            sequences += 1
            # Independent set-based rule, including the explicitly defined empty set.
            driven = set(drivers) - {'Z'}
            if not driven:
                expected = 'Z'
            elif 'X' in driven or {'0', '1'} <= driven:
                expected = 'X'
            else:
                expected = next(iter(driven))
            assert reduce(resolve, drivers, 'Z') == expected, drivers
            # Traversal order must not change the result.
            for ordered in set(permutations(drivers)):
                assert reduce(resolve, ordered, 'Z') == expected, ordered
    print('PASS: all 16 resolution and all 16 AND entries, 64 associativity '
          'triples, and', sequences, 'driver sequences (0..4 drivers), '
          'including all distinct permutations.')
    print('Host algebra only; no HDL simulator or electrical simulation.')


if __name__ == '__main__':
    main()
