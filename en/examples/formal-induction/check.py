#!/usr/bin/env python3
"""EX-066: complete enumeration of a finite host model, not a formal tool."""
from itertools import product

STATES = list(product((0, 1), repeat=3))
INPUTS = (0, 1)
INITIAL = (0, 0, 0)


def step(state, u, mutant=False):
    x, y, z = state
    if mutant and state == (1, 1, 0) and u == 1:
        return (1, 0, 0)
    if x == y:
        return (u, u, 0)
    return (1, 0, 0)


def prop(s):
    x, y, _ = s
    return not x or bool(y)


def weak(s):
    return s[2] == 0


def strong(s):
    return s[0] == s[1] and s[2] == 0


def closure(mutant=False):
    reached = {INITIAL}
    while True:
        extra = {step(s, u, mutant) for s in reached for u in INPUTS}
        new = reached | extra
        if new == reached:
            return reached
        reached = new


def witnesses(predicate, mutant=False):
    return {(s, u, step(s, u, mutant)) for s in STATES for u in INPUTS
            if predicate(s) and not predicate(step(s, u, mutant))}


def bounded_bad_paths(depth, mutant=False, allow=lambda u: True):
    # Counts paths of exactly k edges for each k=1..depth; no path means no witness.
    found = []
    for k in range(1, depth + 1):
        for inputs in product(INPUTS, repeat=k):
            if not all(allow(u) for u in inputs):
                continue
            state = INITIAL
            for u in inputs:
                state = step(state, u, mutant)
            if not prop(state):
                found.append((inputs, state))
    return found


def main():
    assert len(STATES) == 8 and len(INPUTS) * len(STATES) == 16
    reached = closure()
    assert reached == {(0, 0, 0), (1, 1, 0)}
    assert all(prop(s) and weak(s) and strong(s) for s in reached)
    weak_counterexamples = witnesses(lambda s: prop(s) and weak(s))
    assert weak_counterexamples == {((0, 1, 0), 0, (1, 0, 0)),
                                    ((0, 1, 0), 1, (1, 0, 0))}
    assert not witnesses(weak)
    assert not witnesses(lambda s: prop(s) and strong(s))
    assert not witnesses(strong)
    assert prop(INITIAL) and weak(INITIAL) and strong(INITIAL)
    assert not bounded_bad_paths(4)
    # The mutation changes exactly the hand-specified state/input pair.
    assert {(s, u) for s in STATES for u in INPUTS if step(s, u) != step(s, u, True)} == {((1, 1, 0), 1)}
    assert not bounded_bad_paths(1, mutant=True)
    assert bounded_bad_paths(2, mutant=True) == [((1, 1), (1, 0, 0))]
    assert closure(True) == {(0, 0, 0), (1, 1, 0), (1, 0, 0)}
    allowed = [u for u in INPUTS if u == 0 and u == 1]
    assert not allowed
    assert not bounded_bad_paths(4, mutant=True, allow=lambda u: u == 0 and u == 1)
    assert step(INITIAL, 1) == (1, 1, 0)  # satisfiable trigger witness
    print('PASS base: 000; reachable: 000, 110; 8 states and 16 transitions')
    print('PASS weak induction fails: 010 --0/1--> 100; strong induction holds')
    print('PASS mutant: depth 1 no violation; depth 2 input 1,1 reaches 100')
    print('PASS contradictory input assumptions: zero legal first steps; u=1 alone is satisfiable')

if __name__ == '__main__':
    main()
