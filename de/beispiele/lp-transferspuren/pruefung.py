#!/usr/bin/env python3
"""EX-054: LP-01 host models and a transaction queue; not HDL execution."""
from collections import deque
from random import Random


class Model:
    def __init__(self, fault=None):
        self.pending = False
        self.data = 0
        self.fault = fault

    def edge(self, reset, valid, word, ready):
        old_pending, old_data = self.pending, self.data
        in_ready = not old_pending or ready
        accept_in = bool(not reset and valid and in_ready)
        accept_out = bool(not reset and old_pending and ready)
        if self.fault == 'reset-count' and reset:
            accept_in = bool(valid and in_ready)
            accept_out = bool(old_pending and ready)
        if reset:
            self.pending = False
        elif self.fault == 'overwrite' and old_pending and not ready and valid:
            self.data = word ^ 0xFF
        elif self.fault == 'drop-exchange' and accept_in and accept_out:
            self.pending = False
            self.data = word ^ 0xFF
        else:
            self.pending = bool(accept_in or (old_pending and not accept_out))
            if accept_in:
                self.data = word ^ 0xFF
        return in_ready, old_pending, old_data, accept_in, accept_out


# r, valid, input data, out_ready; expected input/output transfers, pending, data
TRACE = [
    (1,0,0x00,1, 0,0,0,0x00),
    (0,1,0x12,1, 1,0,1,0xED),
    (0,1,0x34,0, 0,0,1,0xED),
    (0,1,0x34,0, 0,0,1,0xED),
    (0,1,0x34,1, 1,1,1,0xCB),
    (0,1,0x80,1, 1,1,1,0x7F),
    (1,1,0x00,1, 0,0,0,0x7F),
    (0,1,0xFF,0, 1,0,1,0x00),
    (0,0,0x00,1, 0,1,0,0x00),
    (0,1,0x5A,1, 1,0,1,0xA5),
    (0,0,0x00,1, 0,1,0,0xA5),
]


def verify_sequence(inputs, fault=None, check_trace=False):
    model = Model(fault)
    queue = deque()  # only accepted, not-yet-delivered values
    held_offer = None
    delivered, aborted, stalls = [], [], 0
    for edge, (r, iv, word, ready) in enumerate(inputs):
        if held_offer is not None and not r:
            assert iv and word == held_offer, f'edge {edge}: sender violated hold'
        # Derive both interface outputs from the oracle queue before the edge,
        # not from the candidate whose behavior is being checked.
        expected_ir = bool(not queue or ready)
        expected_ov = bool(queue)
        expected_in = bool(not r and iv and expected_ir)
        expected_out = bool(not r and expected_ov and ready)
        ir, ov, od, ain, aout = model.edge(r, iv, word, ready)
        assert ir == expected_ir, f'edge {edge}: input ready mismatch'
        assert ov == expected_ov, f'edge {edge}: output valid mismatch'
        assert (ain, aout) == (expected_in, expected_out), f'edge {edge}: event mismatch'
        if r:
            aborted.extend(queue)
            queue.clear()
        else:
            if ov:
                assert queue and od == queue[0], f'edge {edge}: output mismatch'
            if expected_out:
                delivered.append(queue.popleft())
            if expected_in:
                queue.append(255 - word)  # mathematical byte complement, not XOR model
            if iv and not ir:
                stalls += 1
        assert len(queue) == int(model.pending), f'edge {edge}: occupancy mismatch'
        if queue:
            assert model.data == queue[0], f'edge {edge}: stored data mismatch'
        if check_trace:
            row = TRACE[edge]
            assert (ain, aout, model.pending, model.data) == tuple(row[4:]), (edge, row)
        held_offer = word if iv and not ir and not r else None
    return delivered, aborted, stalls


def main():
    inputs = [row[:4] for row in TRACE]
    delivered, aborted, stalls = verify_sequence(inputs, check_trace=True)
    assert delivered == [0xED, 0xCB, 0x00, 0xA5]
    assert aborted == [0x7F] and stalls == 2
    # Verify exact diagnostic, so an unrelated failure is not a mutation success.
    for fault, expected in [('overwrite', 'edge 2: stored data mismatch'),
                            ('drop-exchange', 'edge 4: occupancy mismatch'),
                            ('reset-count', 'edge 6: event mismatch')]:
        try:
            verify_sequence(inputs, fault=fault)
        except AssertionError as exc:
            assert str(exc) == expected, (fault, str(exc), expected)
            print(f'PASS: {fault} detected: {exc}')
        else:
            raise AssertionError(f'{fault} escaped')
    rng = Random(54054)
    inputs = []
    pending_offer = None
    # Generate sender hold correctly based on the reference interface occupancy.
    busy = False
    for _ in range(6000):
        r = rng.randrange(37) == 0
        ready = rng.randrange(4) != 0
        if pending_offer is None:
            iv = rng.randrange(4) != 0
            word = rng.randrange(256)
        else:
            iv, word = True, pending_offer
        ir = not busy or ready
        ain = bool(not r and iv and ir)
        aout = bool(not r and busy and ready)
        if r:
            busy = False
        else:
            busy = bool(ain or (busy and not aout))
        pending_offer = word if iv and not ir and not r else None
        inputs.append((r, iv, word, ready))
    delivered, aborted, stalls = verify_sequence(inputs)
    print(f'PASS: 11-edge trace and 6000 host edges; delivered={len(delivered)}, aborted={len(aborted)}, stalls={stalls}')
    print('Scope: Python host models only; no pseudocode or C# HDL execution.')


if __name__ == '__main__':
    main()
