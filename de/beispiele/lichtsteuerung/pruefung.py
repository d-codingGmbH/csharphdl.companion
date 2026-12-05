#!/usr/bin/env python3
"""EX-032: finite host-model check, not a C# HDL simulation or EDA run."""
from itertools import product

# Independently tabulated next-mode oracle, indexed by old mode, reset, press.
EXPECTED_MODE = {
    'A': (('A', 'E'), ('A', 'A')),
    'E': (('E', 'U'), ('A', 'A')),
    'U': (('U', 'A'), ('A', 'A')),
}
EXPECTED_LIGHT = {'A': (0, 1), 'E': (1, 1), 'U': (0, 0)}


def implementation(mode, reset, press, dark):
    """Host model of the specified transition and post-update output."""
    if reset:
        mode = 'A'
    elif press:
        mode = {'A': 'E', 'E': 'U', 'U': 'A'}[mode]
    light = dark if mode == 'A' else int(mode == 'E')
    return mode, light


def main():
    cases = 0
    for old, reset, press, dark in product('AEU', (0, 1), (0, 1), (0, 1)):
        mode = EXPECTED_MODE[old][reset][press]
        expected = mode, EXPECTED_LIGHT[mode][dark]
        actual = implementation(old, reset, press, dark)
        if actual != expected:
            raise AssertionError((old, reset, press, dark, expected, actual))
        cases += 1
    # Input sequence and expected output were independently derived from the table.
    trace = [
        (0, 0, 1, 'A', 1), (0, 1, 1, 'E', 1),
        (0, 0, 0, 'E', 1), (0, 1, 1, 'U', 0),
        (0, 0, 0, 'U', 0), (0, 1, 1, 'A', 1),
        (0, 1, 1, 'E', 1), (1, 1, 1, 'A', 1),
    ]
    mode = 'A'
    for reset, press, dark, expected_mode, expected_light in trace:
        mode, light = implementation(mode, reset, press, dark)
        assert (mode, light) == (expected_mode, expected_light)
    # A wrong press-first choice changes E to U rather than reset's A.
    assert implementation('E', 1, 1, 1) == ('A', 1)
    wrong_mode = {'A': 'E', 'E': 'U', 'U': 'A'}['E']
    assert (wrong_mode, EXPECTED_LIGHT[wrong_mode][1]) == ('U', 0)
    print(f'PASS: {cases} abstract host-model cases and {len(trace)} trace edges; no C# HDL or EDA run.')


if __name__ == '__main__':
    main()
