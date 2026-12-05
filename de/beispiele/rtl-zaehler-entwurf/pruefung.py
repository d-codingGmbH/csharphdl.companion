#!/usr/bin/env python3
"""EX-046: host-only counter models; does not execute the pseudocode or HDL."""


def width(n):
    if not 1 <= n <= 16:
        raise ValueError("N outside the teaching contract")
    return max(1, (n - 1).bit_length())


def reference(n, q, reset, enable):
    # Arithmetic definition from the contract, separate from the branch model.
    if reset or q >= n:
        return 0
    return (q + enable) % n


def branch_model(n, q, reset, enable):
    if reset:
        return 0
    if q >= n:
        return 0
    if not enable:
        return q
    if q == n - 1:
        return 0
    return q + 1


def bad_enable_first(n, q, reset, enable):
    # Intentional mutation: holding before both reset and recovery.
    if not enable:
        return q
    return branch_model(n, q, reset, enable)


def main():
    comparisons = 0
    for n in range(1, 17):
        for q in range(1 << width(n)):
            for reset in (0, 1):
                for enable in (0, 1):
                    expected = reference(n, q, reset, enable)
                    actual = branch_model(n, q, reset, enable)
                    assert actual == expected, (n, q, reset, enable, expected, actual)
                    assert 0 <= actual < n
                    comparisons += 1
    assert [width(n) for n in (1, 2, 3, 6, 8, 9, 16)] == [1, 1, 2, 3, 3, 4, 4]
    q = 4
    expected_trace = [5, 0, 0, 1, 0, 1, 1, 2]
    for (reset, enable), expected in zip(
        [(0, 1), (0, 1), (0, 0), (0, 1), (1, 1), (0, 1), (0, 0), (0, 1)],
        expected_trace,
        strict=True,
    ):
        q = branch_model(6, q, reset, enable)
        assert q == expected
    assert branch_model(6, 6, 0, 0) == 0
    assert branch_model(6, 7, 0, 1) == 0
    assert branch_model(6, 3, 1, 0) == 0
    assert bad_enable_first(6, 6, 0, 0) == 6
    assert bad_enable_first(6, 3, 1, 0) == 3
    assert branch_model(1, 0, 0, 1) == 0
    assert branch_model(1, 1, 0, 0) == 0
    for invalid in (0, 17):
        try:
            width(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid parameter accepted: {invalid}")
    print(f"EX-046: {comparisons} state/input cases, 8 trace edges and two mutation witnesses passed")
    print("Scope: Python host models only; no execution of HDL or pseudocode.")


if __name__ == "__main__":
    main()
