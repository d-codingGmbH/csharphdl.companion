#!/usr/bin/env python3
"""EX-042: independent Python transition comparison, not HDL simulation."""
from itertools import product


def candidate(a, b, reset, load, enable, x, y):
    """Transition written in the priority order of the teaching model."""
    if reset:
        na, nb = 0, 0
    elif load:
        na, nb = x, y
    elif enable:
        na, nb = b, a
    else:
        na, nb = a, b
    return na, nb


def expected(a, b, reset, load, enable, x, y):
    """Calculate a disjoint selector, then independently select both results."""
    selectors = (bool(reset), not reset and bool(load),
                 not reset and not load and bool(enable),
                 not reset and not load and not enable)
    assert sum(selectors) == 1
    choices_a = (0, x, b, a)
    choices_b = (0, y, a, b)
    return (sum(t * v for t, v in zip(selectors, choices_a)),
            sum(t * v for t, v in zip(selectors, choices_b)))


def faulty_sequential(a, b, reset, load, enable, x, y):
    if not reset and not load and enable:
        a = b
        b = a  # Deliberate fault: the old A was overwritten.
        return a, b
    return candidate(a, b, reset, load, enable, x, y)


def faulty_priority(a, b, reset, load, enable, x, y):
    if load:
        return x, y  # Deliberate fault: load incorrectly precedes reset.
    return candidate(a, b, reset, load, enable, x, y)


def main():
    cases = 0
    fault_counts = [0, 0]
    for a, b, reset, load, enable, x, y in product(range(4), range(4), range(2),
                                                     range(2), range(2), range(4), range(4)):
        args = a, b, reset, load, enable, x, y
        wanted = expected(*args)
        assert candidate(*args) == wanted, args
        fault_counts[0] += faulty_sequential(*args) != wanted
        fault_counts[1] += faulty_priority(*args) != wanted
        cases += 1
    assert cases == 2048
    assert fault_counts[0] > 0 and fault_counts[1] > 0
    # Inputs and expected old/new state are fixed separately from both functions.
    trace = [
        # old A,B; R,L,E; X,Y; next A,B
        (1, 2, 0, 0, 1, 0, 0, 2, 1),
        (2, 1, 0, 0, 0, 0, 0, 2, 1),
        (2, 1, 0, 1, 1, 3, 1, 3, 1),
        (3, 1, 0, 0, 1, 0, 0, 1, 3),
        (1, 3, 1, 1, 1, 2, 3, 0, 0),
        (0, 0, 0, 1, 0, 2, 3, 2, 3),
        (2, 3, 0, 0, 1, 0, 0, 3, 2),
        (3, 2, 0, 0, 0, 0, 0, 3, 2),
    ]
    previous = None
    for edge, row in enumerate(trace, 1):
        a, b, r, l, e, x, y, na, nb = row
        if previous is not None:
            assert (a, b) == previous, edge
        assert candidate(a, b, r, l, e, x, y) == (na, nb), edge
        previous = na, nb
    print(f'PASS: {cases} binary transitions and {len(trace)} trace edges.')
    print(f'PASS: faulty sequential swap detected in {fault_counts[0]} cases; '
          f'faulty reset priority detected in {fault_counts[1]} cases.')
    print('Python host model only; no C# HDL scheduler or hardware tested.')


if __name__ == '__main__':
    main()
