#!/usr/bin/env python3
"""EX-043: explicit host-model truth tables; not an HDL tool or synthesis."""
from itertools import product


def complete(select: int, a: int, b: int) -> int:
    # This local sequential calculation gives the explicit overwrite priority.
    value = a
    if select == 1:
        value = b
    return value


def incomplete(select: int, a: int, b: int, previous: int) -> int:
    # Explicitly chosen retention hypothesis; other profiles may reject it.
    value = previous
    if select == 1:
        value = b
    return value


def main() -> None:
    # Independent literal truth table in index order (s,a,b).
    mux_truth = (0, 0, 1, 1, 0, 1, 0, 1)
    for s, a, b in product((0, 1), repeat=3):
        assert complete(s, a, b) == mux_truth[(s << 2) | (a << 1) | b]

    # Independent literal table in index order (s,a,b,old).
    retention_truth = (0, 1, 0, 1, 0, 1, 0, 1,
                       0, 0, 1, 1, 0, 0, 1, 1)
    disagreements = []
    for s, a, b, previous in product((0, 1), repeat=4):
        idx = (s << 3) | (a << 2) | (b << 1) | previous
        actual = incomplete(s, a, b, previous)
        assert actual == retention_truth[idx]
        if actual != mux_truth[(s << 2) | (a << 1) | b]:
            disagreements.append((s, a, b, previous))
    assert len(disagreements) == 4
    assert set(disagreements) == {(0, 0, 0, 1), (0, 0, 1, 1),
                                   (0, 1, 0, 0), (0, 1, 1, 0)}

    # Same current (s,a,b) = (0,0,1), independently chosen prior histories.
    # Each history first writes b while selected; the current input then holds.
    initial = 0
    previous_h1 = incomplete(1, 0, 1, initial)
    previous_h2 = incomplete(1, 0, 0, initial)
    current_h1 = incomplete(0, 0, 1, previous_h1)
    current_h2 = incomplete(0, 0, 1, previous_h2)
    assert (previous_h1, previous_h2, current_h1, current_h2) == (1, 0, 1, 0)
    assert complete(0, 0, 1) == 0
    print('PASS: 8 binary complete-function cases; 16 explicit-retention cases.')
    print('PASS: 4 of 16 retention cases differ from the complete mux contract.')
    print('PASS: same inputs (0,0,1), histories H1/H2 yield 1/0; mux expects 0.')
    print('Host model only; no C# HDL, synthesis, four-state or timing test.')


if __name__ == '__main__':
    main()
