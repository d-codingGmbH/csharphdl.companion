"""EX-065: endliche Hostzustandsräume und eine kürzeste Fehlerspur."""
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
    # Mutation: Beim Leeren wird das bisherige Bit statt 0 behalten.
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
    # Handgegebene Erwartungsmengen und minimale Fehlerspur.
    good_depth, _ = breadth_first()
    assert good_depth == {(0, 0): 0, (1, 1): 1, (1, 0): 1}
    assert set(STATES) - set(good_depth) == {(0, 1)}
    assert all(invariant(s) for s in good_depth)
    # Induktionsschritt über alle I-Zustände und alle 16 Eingaben.
    assert all(invariant(transition(s, i)) for s in STATES if invariant(s) for i in INPUTS)
    bad_depth, bad_parent = breadth_first(mutation=True)
    assert bad_depth[(0, 1)] == 2
    expected = [((0, 0), (0, 1, 0, 0), (1, 1)),
                ((1, 1), (0, 0, 0, 1), (0, 1))]
    assert trace_to((0, 1), bad_parent) == expected
    assert not invariant((0, 1))
    # Alle Zustände mit Abstand 0 oder 1 erfüllen I; kein kürzerer Gegenfall.
    assert all(invariant(s) for s, d in bad_depth.items() if d < 2)
    assert all(transition(s, i, True) in STATES for s in STATES for i in INPUTS)
    print('EX-065 korrekt: erreichbar {(0,0),(1,0),(1,1)}; (0,1) unerreichbar')
    print('EX-065 Mutation: minimale Gegenbeispielspur Länge 2', expected)
    print('Induktion: 3 Invariantenzustände x 16 Eingaben abgeschlossen')


if __name__ == '__main__':
    main()
