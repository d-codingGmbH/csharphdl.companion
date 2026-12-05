"""EX-065: explore finite state spaces on the host and find a shortest counterexample."""
from collections import deque
from itertools import product

STATES = tuple(product((0, 1), repeat=2))
INPUTS = tuple(product((0, 1), repeat=4))  # reset, valid, x, ready
START = (0, 0)


def transition(state, inputs, mutation=False):
    p, bit = state
    reset, valid, x, ready = inputs
    if reset:
        return (0, 0)
    if p and not ready:
        return state
    if valid:
        return (1, 1 - x)
    # The mutant keeps the old bit when the buffer is emptied.
    return (0, bit if mutation else 0)


def breadth_first(mutation=False):
    queue = deque([START])
    depth = {START: 0}
    parent = {}
    while queue:
        state = queue.popleft()
        for inp in INPUTS:
            nxt = transition(state, inp, mutation)
            if nxt not in depth:
                depth[nxt] = depth[state] + 1
                parent[nxt] = (state, inp)
                queue.append(nxt)
    return depth, parent


def trace_to(state, parents):
    steps = []
    while state != START:
        previous, inp = parents[state]
        steps.append((previous, inp, state))
        state = previous
    return list(reversed(steps))


def invariant(state):
    p, bit = state
    return p == 1 or bit == 0


def main():
    # The expected state sets and shortest counterexample were derived by hand.
    good_depth, _ = breadth_first()
    assert good_depth == {(0, 0): 0, (1, 1): 1, (1, 0): 1}
    assert set(STATES) - set(good_depth) == {(0, 1)}
    assert all(invariant(s) for s in good_depth)
    # Check the inductive step for every state satisfying I and all 16 input combinations.
    assert all(invariant(transition(s, i)) for s in STATES if invariant(s) for i in INPUTS)
    bad_depth, bad_parent = breadth_first(mutation=True)
    assert bad_depth[(0, 1)] == 2
    expected = [((0, 0), (0, 1, 0, 0), (1, 1)),
                ((1, 1), (0, 0, 0, 1), (0, 1))]
    assert trace_to((0, 1), bad_parent) == expected
    assert not invariant((0, 1))
    # All states at distance 0 or 1 satisfy I, which rules out a shorter counterexample.
    assert all(invariant(s) for s, d in bad_depth.items() if d < 2)
    assert all(transition(s, i, True) in STATES for s in STATES for i in INPUTS)
    print('EX-065 original model: reachable states {(0,0),(1,0),(1,1)}. State (0,1) is unreachable.')
    print('EX-065 mutant: shortest counterexample has length 2', expected)
    print('Inductive step checked for all 16 input combinations from each of the 3 states satisfying the invariant.')


if __name__ == '__main__':
    main()
