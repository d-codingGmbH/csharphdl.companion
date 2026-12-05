#!/usr/bin/env python3
"""Finite manually-derived LP-01 change comparison; no EDA or agent run."""
# (reset, in_valid, input byte, out_ready) sampled before each edge.
STEPS = [(1,1,0x7E,1), (0,1,0x12,0), (0,1,0x34,1),
         (0,1,0x34,1), (0,0,0,1)]
# Oracle tuples: pre pending/data, ready, input/output transfer,
# post pending/data. Test-only fixture: initially empty, stale bits D0.
REFERENCE = [(0,0xD0,1,0,0,0,0xD0), (0,0xD0,1,1,0,1,0xED),
             (1,0xED,1,1,1,1,0xCB), (1,0xCB,1,1,1,1,0xCB),
             (1,0xCB,1,0,1,0,0xCB)]
PROPOSAL = [(0,0xD0,1,0,0,0,0xD0), (0,0xD0,1,1,0,1,0xED),
            (1,0xED,0,0,1,0,0xED), (0,0xED,1,1,0,1,0xCB),
            (1,0xCB,0,0,1,0,0xCB)]

def simulate(proposal):
    pending, data = 0, 0xD0
    queue, accepted, delivered, trace = [], [], [], []
    held_offer = None
    for edge, (reset, valid, word, out_ready) in enumerate(STEPS):
        if not reset and held_offer is not None and (not valid or word != held_offer):
            raise AssertionError(f'source violated hold at edge {edge}')
        pre_pending, pre_data = pending, data
        ready = int(not pending or (out_ready and not proposal))
        take_in = int(not reset and valid and ready)
        take_out = int(not reset and pending and out_ready)
        if reset:
            queue.clear()
            pending = 0
        else:
            if take_out:
                if not queue or queue.pop(0) != data:
                    raise AssertionError(f'output ordering failed at edge {edge}')
                delivered.append(data)
            if take_in:
                accepted.append(word)
                queue.append(word ^ 0xFF)
                pending, data = 1, word ^ 0xFF
            elif take_out:
                pending = 0
        if len(queue) != pending:
            raise AssertionError(f'queue mismatch at edge {edge}')
        held_offer = word if not reset and valid and not ready else None
        trace.append((pre_pending,pre_data,ready,take_in,take_out,pending,data))
    return trace, accepted, delivered

for proposal, expected, expected_in, expected_out in [
    (False, REFERENCE, [0x12,0x34,0x34], [0xED,0xCB,0xCB]),
    (True, PROPOSAL, [0x12,0x34], [0xED,0xCB])]:
    got, accepted, delivered = simulate(proposal)
    if got != expected or accepted != expected_in or delivered != expected_out:
        raise SystemExit(f'unexpected trace: proposal={proposal}: {got}, {accepted}, {delivered}')
if REFERENCE[2][2:5] != (1,1,1) or PROPOSAL[2][2:5] != (0,0,1):
    raise SystemExit('exchange distinction missing')
print('PASS: EX-102 two finite host traces against hand-derived expected states')
print('edge 2: reference ready/input/output=1/1/1, proposal=0/0/1')
print('scope: no agent run, HDL execution, synthesis, or timing measurement')
