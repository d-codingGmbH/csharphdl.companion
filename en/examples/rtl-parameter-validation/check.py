#!/usr/bin/env python3
"""EX-051: independently check a bounded parameterized host teaching model."""


def model(n, width, enabled, address, data):
    if type(n) is not int or not 1 <= n <= 9:
        raise ValueError('N must be an integer in 1..9')
    required = max(1, (n - 1).bit_length())
    if type(width) is not int or width != required:
        raise ValueError('wrong index width')
    if type(enabled) is not bool or type(address) is not int or not 0 <= address < 2**width:
        raise ValueError('invalid binary input')
    if len(data) != n or any(type(x) is not int or not 0 <= x <= 255 for x in data):
        raise ValueError('wrong data bank')
    if enabled and address < n:
        return 1, data[address], 1 << address
    return 0, 0, 0


def reference(n, enabled, address, data):
    # Reference selects by matching the address against the complete set of
    # explicitly enumerated slots, rather than calculating a one-hot shift.
    matches = [slot for slot in range(n) if enabled and slot == address]
    flags = [int(slot in matches) for slot in range(n)]
    return (len(matches), sum(data[slot] for slot in matches),
            sum(flag * 2**slot for slot, flag in enumerate(flags)))


def main():
    tables = {1: (1, [True, False]),
              3: (2, [True, True, True, False]),
              5: (3, [True, True, True, True, True, False, False, False]),
              8: (3, [True] * 8),
              9: (4, [True] * 9 + [False] * 7)}
    for n, (width, expected) in tables.items():
        data = [(19 + 37 * slot) % 256 for slot in range(n)]
        observed = [bool(model(n, width, True, address, data)[0]) for address in range(2**width)]
        assert observed == expected, (n, observed, expected)
    count = 0
    for n in range(1, 10):
        width = max(1, (n - 1).bit_length())
        data = [(19 + 37 * slot) % 256 for slot in range(n)]
        for enabled in (False, True):
            for address in range(2**width):
                assert model(n, width, enabled, address, data) == reference(n, enabled, address, data)
                count += 1
    for n, width, data in [(0, 1, []), (-1, 1, []), (None, 1, []), (True, 1, [0]),
                           (10, 4, [0] * 10), (3, 1, [0] * 3), (3, 3, [0] * 3), (1, 0, [0])]:
        try:
            model(n, width, True, 0, data)
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid configuration accepted: N={n}, W={width}')
    data = [19, 56, 93, 130, 167]
    # Each counterexample checks its characteristic expected and wrong values.
    expected = model(5, 3, True, 1, data)
    masked_alias = (1, data[1 & (5 - 1)], 1 << (1 & (5 - 1)))
    assert expected == (1, 56, 2) and masked_alias == (1, 19, 1)
    expected = model(5, 3, True, 4, data)
    fixed_four_bit_mask = (1, data[4], (1 << 4) & 0xF)
    assert expected == (1, 167, 16) and fixed_four_bit_mask == (1, 167, 0)
    expected = model(3, 2, True, 3, data[:3])
    wrapped = (1, data[3 % 3], 1 << (3 % 3))
    assert expected == (0, 0, 0) and wrapped == (1, 19, 1)
    print(f'PASS: {count} exhaustive enabled/address cases for N=1..9; five explicit range tables')
    print('PASS: eight rejected configurations; alias, fixed mask, and wrap mutations distinguished')
    print('Python host model only; no C# HDL execution or hardware test.')


if __name__ == '__main__':
    main()
