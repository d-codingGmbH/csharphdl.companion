#!/usr/bin/env python3
"""EX-109: check a finite, clocked teaching contract using host models only."""

if not __debug__:
    raise SystemExit('Run without Python optimization (-O or -OO): checks require assertions.')


def configuration(n, mode):
    if type(n) is not int or not 0 <= n <= 4:
        raise ValueError('N must be an integer in 0..4')
    if type(mode) is not str or mode not in ('COPY', 'INVERT'):
        raise ValueError('mode must be COPY or INVERT')


def inputs(data, enable, reset):
    if (type(data) not in (list, tuple) or len(data) != 4
            or any(type(x) is not int or not 0 <= x <= 255 for x in data)):
        raise ValueError('four unsigned input bytes required')
    if type(enable) is not int or not 0 <= enable <= 15 or type(reset) is not bool:
        raise ValueError('invalid enable mask or reset')


class TeachingBank:
    """List-based model. Its initial state represents an already reset bank."""

    def __init__(self, n, mode, fault=None):
        configuration(n, mode)
        self.n, self.mode, self.fault = n, mode, fault
        self.q = [0 for _ in range(n)]

    def step(self, data, enable, reset=False):
        inputs(data, enable, reset)
        future = self.q.copy()
        for i in range(self.n):
            if self.fault == 'omitted' and i == self.n - 1:
                continue
            if reset and self.fault != 'ignore-reset':
                future[i] = 0
            elif not reset and (enable & (1 << i) or self.fault == 'ignore-enable'):
                source = 0 if self.fault == 'duplicate-input' and i == 1 else i
                invert = self.mode == 'INVERT'
                if self.fault == 'wrong-branch':
                    invert = not invert
                future[i] = data[source] ^ (255 if invert else 0)
        if self.fault == 'merged-state' and self.n > 1:
            future = [future[-1] for _ in future]
        self.q = future
        output = list(self.q) + [0] * (4 - self.n)
        if self.fault == 'swap-output' and self.n > 1:
            output[0], output[1] = output[1], output[0]
        return sum(byte << (8 * i) for i, byte in enumerate(output))


def oracle(previous, n, mode, data, enable, reset):
    """Arithmetic reference: construct the next packed word, independently of the list model."""
    # Byte extraction and assembly use division/multiplication, not the model's
    # list of registers or bitwise XOR. Inactive positions contribute nothing.
    result = 0
    for byte_index in range(4):
        if byte_index >= n or reset:
            value = 0
        elif (enable // (2 ** byte_index)) % 2:
            value = data[byte_index] if mode == 'COPY' else 255 - data[byte_index]
        else:
            value = (previous // (256 ** byte_index)) % 256
        result += value * (256 ** byte_index)
    return result


def topology(n, mode):
    """Symbolic host representation of the selected branch and output wiring."""
    configuration(n, mode)
    return [(i, 'lane', mode, 8 * i, 8 * i + 7) for i in range(n)] + [
        (i, 'constant-zero', None, 8 * i, 8 * i + 7) for i in range(n, 4)
    ]


def checked_sequence(n, mode, steps):
    bank = TeachingBank(n, mode)
    expected = 0  # all sequences begin from the explicitly reset state
    for data, enable, reset in steps:
        expected = oracle(expected, n, mode, data, enable, reset)
        actual = bank.step(data, enable, reset)
        assert actual == expected, (n, mode, data, enable, reset, actual, expected)
    return expected


def main():
    zero = [0, 0, 0, 0]
    first = [1, 3, 0, 0]
    second = [2, 9, 0, 0]
    steps = [(zero, 0, True), (first, 3, False)]
    assert checked_sequence(2, 'COPY', steps) == 0x00000301
    assert checked_sequence(2, 'COPY', steps + [(second, 1, False)]) == 0x00000302
    assert checked_sequence(2, 'INVERT', steps) == 0x0000FCFE
    sequences = 0
    for n in range(5):
        for mode in ('COPY', 'INVERT'):
            wires = topology(n, mode)
            assert len(wires) == 4 and [row[0] for row in wires] == [0, 1, 2, 3]
            assert [row[1] for row in wires] == ['lane'] * n + ['constant-zero'] * (4 - n)
            assert [row[2] for row in wires] == [mode] * n + [None] * (4 - n)
            assert [(row[3], row[4]) for row in wires] == [(0, 7), (8, 15), (16, 23), (24, 31)]
            for enable in range(16):
                for data in ([0, 1, 128, 255], [1, 3, 85, 170]):
                    sequence = [(zero, 15, True), (data, enable, False),
                                ([2, 9, 254, 127], 15 ^ enable, False),
                                ([99, 77, 55, 33], 0, False),
                                ([1, 2, 3, 4], 15, True)]
                    assert checked_sequence(n, mode, sequence) == 0
                    sequences += 1
    for n, mode in [(-1, 'COPY'), (5, 'COPY'), (True, 'COPY'), (2.0, 'COPY'),
                    (None, 'COPY'), (1, 'copy'), (1, ''), (1, None), (1, True)]:
        try:
            TeachingBank(n, mode)
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid configuration accepted: {n!r}, {mode!r}')
    # Every faulty implementation executes on a targeted trace; the wrong value
    # is recorded rather than merely asserting that an injected error exists.
    faults = {
        'omitted': (steps, 0x00000301, 0x00000001),
        'duplicate-input': (steps, 0x00000301, 0x00000101),
        'swap-output': (steps, 0x00000301, 0x00000103),
        'wrong-branch': (steps, 0x00000301, 0x0000FCFE),
        'merged-state': (steps, 0x00000301, 0x00000303),
        'ignore-enable': (steps + [(second, 1, False)], 0x00000302, 0x00000902),
        'ignore-reset': (steps + [(zero, 0, True)], 0x00000000, 0x00000301),
    }
    for name, (trace, expected, wrong) in faults.items():
        assert checked_sequence(2, 'COPY', trace) == expected
        mutant = TeachingBank(2, 'COPY', name)
        for data, enable, reset in trace:
            observed = mutant.step(data, enable, reset)
        assert observed == wrong and observed != expected, (name, observed, wrong)
    print(f'PASS: {sequences} sequences across N=0..4, both modes and all enable masks')
    print(f'PASS: explicit traces, 9 invalid configurations and {len(faults)} executed mutations')
    print('Python host models only; no C# HDL elaboration, HDL execution or hardware test.')


if __name__ == '__main__':
    main()
