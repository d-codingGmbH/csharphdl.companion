#!/usr/bin/env python3
"""EX-049: Exhaustive Python models, no execution of HDL or pseudocode."""

from itertools import product

WAIT, BUSY, PRESENT, INVALID = range(4)


def reference(state, reset, start, done, ready):
    # Table-based teaching contract, with reset taking precedence.
    if reset:
        next_state = WAIT
    else:
        table = {
            WAIT: (WAIT, BUSY)[start],
            BUSY: (BUSY, PRESENT)[done],
            PRESENT: (PRESENT, WAIT)[ready],
            INVALID: WAIT,
        }
        next_state = table[state]
    outputs = (state == WAIT, state == BUSY, state == PRESENT)
    events = (not reset and outputs[0] and bool(start),
              not reset and outputs[2] and bool(ready))
    return next_state, outputs, events


def implementation(state, reset, start, done, ready, mutation=None):
    can_start, work, valid = state == WAIT, state == BUSY, state == PRESENT
    accept = bool(not reset and can_start and start)
    transfer = bool(not reset and valid and ready)
    if mutation == 'reset_late' and state == BUSY and done:
        nxt = PRESENT
    elif reset:
        nxt = WAIT
    elif state == WAIT:
        nxt = PRESENT if mutation == 'skip_busy' and start and done else (BUSY if start else WAIT)
    elif state == BUSY:
        nxt = PRESENT if done else BUSY
    elif state == PRESENT:
        nxt = WAIT if mutation == 'drop_stall' else (WAIT if ready else PRESENT)
    else:
        nxt = WAIT
    return nxt, (can_start, work, valid), (accept, transfer)


for args in product(range(4), range(2), range(2), range(2), range(2)):
    assert implementation(*args) == reference(*args), args

vectors = [
    ((WAIT, 0, 1, 1, 0), 'skip_busy', BUSY, PRESENT),
    ((PRESENT, 0, 0, 0, 0), 'drop_stall', PRESENT, WAIT),
    ((BUSY, 1, 0, 1, 0), 'reset_late', WAIT, PRESENT),
]
for args, mutation, correct, faulty in vectors:
    assert reference(*args)[0] == correct
    assert implementation(*args, mutation=mutation)[0] == faulty
    assert correct != faulty

# State after each edge and accepted/delivered event counts.
inputs = [(0,1,0,0), (0,0,0,0), (0,0,1,0), (0,0,0,0),
          (0,0,0,1), (0,1,1,0), (1,0,1,0)]
state = WAIT
seen = []
for reset, start, done, ready in inputs:
    state, _, events = reference(state, reset, start, done, ready)
    seen.append((state, *events))
assert seen == [(BUSY, True, False), (BUSY, False, False),
                (PRESENT, False, False), (PRESENT, False, False),
                (WAIT, False, True), (BUSY, True, False),
                (WAIT, False, False)]
print('EX-049: 64 state/input cases, 7 trace edges, three mutation witnesses passed.')
print('Scope: Python host models only; no HDL, synthesis or physical implementation.')
