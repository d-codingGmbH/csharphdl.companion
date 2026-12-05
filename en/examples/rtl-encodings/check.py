#!/usr/bin/env python3
"""Check two local state encodings against a symbolic transition table."""
from itertools import product

BINARY = {'I': 0, 'A': 1, 'D': 2}
ONE_HOT = {'I': 1, 'A': 2, 'D': 4}


def implementation(code, reset, start, ready, ack, mapping):
    i, a, d = mapping['I'], mapping['A'], mapping['D']
    if reset:
        return i
    if code == i:
        return a if start else i
    if code == a:
        return d if ready else a
    if code == d:
        return i if ack else d
    return i


def expected(code, reset, start, ready, ack, mapping):
    reverse = {value: key for key, value in mapping.items()}
    symbol = reverse.get(code, 'invalid')
    transitions = {
        'I': 'A' if start else 'I',
        'A': 'D' if ready else 'A',
        'D': 'I' if ack else 'D',
        'invalid': 'I',
    }
    return mapping['I' if reset else transitions[symbol]]


def main():
    cases = 0
    for mapping, width in ((BINARY, 2), (ONE_HOT, 3)):
        for code, reset, start, ready, ack in product(range(1 << width), range(2), range(2), range(2), range(2)):
            actual = implementation(code, reset, start, ready, ack, mapping)
            assert actual == expected(code, reset, start, ready, ack, mapping)
            busy, done = code == mapping['A'], code == mapping['D']
            assert not (busy and done)
            if code not in mapping.values():
                assert not busy and not done and actual == mapping['I']
            cases += 1
        # Every one-bit upset from a valid one-hot word is outside this encoding.
        if mapping == ONE_HOT:
            for word in mapping.values():
                assert all((word ^ (1 << bit)) not in mapping.values() for bit in range(width))
    # Binary 00 -> 01 is a single-bit upset but remains a valid, different state.
    assert BINARY['I'] ^ BINARY['A'] == 1
    assert implementation(3, 0, 0, 0, 0, BINARY) == 0
    print(f'PASS: {cases} encoding/input cases; valid and illegal codes.')
    print('PASS: one-hot single-bit changes rejected; binary 00 -> 01 remains valid.')
    print('Binary host model only; no X/Z, HDL, synthesis or physical fault run.')


if __name__ == '__main__':
    main()
