#!/usr/bin/env python3
"""EX-053: exhaustive single-step Python models, not HDL or pseudocode."""
from itertools import product


def branch_model(pending, data, reset, valid, incoming, ready):
    in_ready = not pending or bool(ready)
    out_valid = bool(pending)
    take_in = not reset and bool(valid) and in_ready
    take_out = not reset and out_valid and bool(ready)
    new_pending, new_data = pending, data
    if reset:
        new_pending = 0
    elif take_in:
        new_pending, new_data = 1, incoming ^ 0xFF
    elif take_out:
        new_pending = 0
    return in_ready, out_valid, bool(take_in), bool(take_out), new_pending, new_data


def queue_reference(pending, data, reset, valid, incoming, ready):
    # Queue operations derive output events from the old item and process
    # removal before insertion; invalid stored data remain physically held.
    queue = [data] if pending else []
    can_add = len(queue) == 0 or bool(ready)
    can_deliver = len(queue) == 1
    take_in = bool(not reset and valid and can_add)
    take_out = bool(not reset and ready and can_deliver)
    stored = data
    if reset:
        queue.clear()
    else:
        if take_out:
            queue.pop(0)
        if take_in:
            queue.append(255 - incoming)
            stored = queue[-1]
    return can_add, can_deliver, take_in, take_out, len(queue), stored


cases = 0
for pending, reset, valid, ready, data, incoming in product(
        (0, 1), (0, 1), (0, 1), (0, 1), range(256), range(256)):
    args = pending, data, reset, valid, incoming, ready
    assert branch_model(*args) == queue_reference(*args), args
    cases += 1

# Concrete exchange, stall, and reset witnesses, using pre-edge data.
assert branch_model(1, 0xED, 0, 1, 0x34, 1) == (True, True, True, True, 1, 0xCB)
assert branch_model(1, 0xED, 0, 1, 0x34, 0) == (False, True, False, False, 1, 0xED)
assert branch_model(1, 0xED, 1, 1, 0x34, 1) == (True, True, False, False, 0, 0xED)
print(f'EX-053: {cases} binary one-step cases and 3 explicit witnesses passed.')
print('Scope: Python host models only; no pseudocode, HDL, EDA or hardware execution.')
