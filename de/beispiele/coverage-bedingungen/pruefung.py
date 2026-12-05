#!/usr/bin/env python3
"""Finite Boolean teaching model: unique-cause MC/DC vs outcome coverage."""
from itertools import combinations, product


def decision(row):
    a, b, c = row
    return a and (b or c)


def mutation(row):
    a, b, c = row
    return a and (b and c)


def witnesses(rows, index):
    for left, right in combinations(rows, 2):
        if left[index] != right[index] and all(left[j] == right[j] for j in range(3) if j != index):
            if decision(left) != decision(right):
                yield left, right


def main():
    all_rows = tuple(product((0, 1), repeat=3))
    weak = ((0, 0, 0), (1, 1, 1))
    strong = ((0, 1, 0), (1, 1, 0), (1, 0, 0), (1, 0, 1))
    assert {decision(row) for row in weak} == {0, 1}
    assert all({row[i] for row in weak} == {0, 1} for i in range(3))
    assert all(decision(row) == mutation(row) for row in weak)
    assert all(tuple(witnesses(strong, i)) for i in range(3))
    assert mutation((1, 1, 0)) != decision((1, 1, 0))
    assert not any(all(tuple(witnesses(rows, i)) for i in range(3))
                   for size in range(4) for rows in combinations(all_rows, size))
    print('PASS: 2-row suite covers both outcomes and each input value but misses the mutation.')
    print('PASS: 4-row suite has unique-cause witnesses for A, B and C and detects the mutation.')
    print('PASS: exhaustive enumeration of smaller row sets confirms four-row minimum for this definition.')
    print('Finite Boolean host calculation only; no tool coverage or HDL execution.')


if __name__ == '__main__':
    main()
