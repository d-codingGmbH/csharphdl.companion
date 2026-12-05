#!/usr/bin/env python3
"""Finite 1-bit buffer abstraction; not a C# HDL formal proof."""
from itertools import product

EMPTY = None


def abstract(pending, data):
    return data if pending else EMPTY


def concrete_step(p, d, reset, valid, x, ready):
    in_ready = not p or bool(ready)
    accept_in = not reset and valid and in_ready
    accept_out = not reset and p and ready
    outputs = (bool(in_ready), bool(p), d if p else None, bool(accept_in), bool(accept_out))
    if reset:
        next_state = (0, d)
    elif accept_in:
        next_state = (1, 1 - x)
    elif accept_out:
        next_state = (0, d)
    else:
        next_state = (p, d)
    return outputs, next_state


def abstract_step(state, reset, valid, x, ready):
    # Reference describes a queue with either no entry or one 1-bit entry.
    full = state is not EMPTY
    can_accept = not full or bool(ready)
    send = bool(not reset and full and ready)
    receive = bool(not reset and valid and can_accept)
    outputs = (bool(can_accept), bool(full), state if full else None, receive, send)
    if reset:
        new = EMPTY
    elif receive:
        new = 1 - x
    elif send:
        new = EMPTY
    else:
        new = state
    return outputs, new


def main():
    total = 0
    for p, d, reset, valid, x, ready in product((0, 1), repeat=6):
        observed, concrete_next = concrete_step(p, d, reset, valid, x, ready)
        expected, abstract_next = abstract_step(abstract(p, d), reset, valid, x, ready)
        assert observed == expected
        assert abstract(*concrete_next) == abstract_next
        total += 1
    # The stale data bit is exposed physically but invalid when the entry is empty.
    assert abstract(0, 0) == abstract(0, 1) is EMPTY
    assert (0, 0)[1] != (0, 1)[1]
    print(f'PASS: {total} concrete state/input transitions preserve observation and abstraction.')
    print('PASS: empty states with stale 0/1 are equivalent only when invalid data is masked.')
    print('Finite 1-bit host model; no HDL, formal tool, timing, X/Z or product proof.')


if __name__ == '__main__':
    main()
