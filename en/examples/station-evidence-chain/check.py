#!/usr/bin/env python3
"""EX-055: transaction-oracle check of an independent LP-01 host model."""
from collections import deque


def step(pending, data, reset, valid, word, ready, fault=None):
    """Candidate transition: outputs and next state from pre-edge inputs."""
    in_ready = (not pending) or ready
    take_in = not reset and valid and in_ready
    take_out = not reset and pending and ready
    if reset and fault != 'reset':
        return False, data, in_ready, False, False
    if fault == 'reset' and reset:
        # Mutation ignores reset when inputs request a replacement.
        take_in, take_out = bool(valid and in_ready), bool(pending and ready)
    if fault == 'stall' and pending and not ready and valid:
        return True, word ^ 0xFF, in_ready, take_in, take_out
    if fault == 'exchange' and take_in and take_out:
        return False, data, in_ready, take_in, take_out
    if take_in:
        return True, word ^ 0xFF, in_ready, take_in, take_out
    if take_out:
        return False, data, in_ready, take_in, take_out
    return pending, data, in_ready, take_in, take_out


# Each tuple: reset, in_valid, input, out_ready. Explicitly empty initial state.
TRACES = {
    'T01': [(0,1,0x00,1),(0,0,0,1),(0,1,0xFF,1),(0,0,0,1),
            (0,1,0x12,1),(0,0,0,1)],
    'T02_T03': [(0,1,0x12,0),(0,1,0x34,0),(0,1,0x34,0),
                (0,1,0x34,1),(0,0,0,1)],
    'T04': [(0,1,0xA5,1),(1,1,0x20,1)],
    'T05': [(0,1,0x10,1),(0,1,0x20,1),(0,1,0x30,1),
            (0,1,0x40,1),(0,0,0,1)],
}
EXPECTED = {'T01': [0xFF, 0x00, 0xED], 'T02_T03': [0xED, 0xCB],
            'T04': [], 'T05': [0xEF, 0xDF, 0xCF, 0xBF]}


def check(name, fault=None):
    queue = deque()
    pending, data = False, 0  # chosen initial condition, not power-on guarantee
    delivered, accepted, aborted = [], 0, 0
    waiting = None
    for edge, (reset, valid, word, ready) in enumerate(TRACES[name]):
        # The environment holds a stalled offered input unless reset aborts it.
        if waiting is not None and not reset:
            assert valid and word == waiting, f'{name} edge {edge}: source changed stalled offer'
        expected_in_ready = not queue or ready
        assert pending == bool(queue), f'{name} edge {edge}: current valid mismatch'
        old_data = data
        next_pending, next_data, got_ready, got_in, got_out = step(
            pending, data, reset, valid, word, ready, fault)
        assert got_ready == expected_in_ready, f'{name} edge {edge}: ready mismatch'
        if queue:
            assert data == queue[0], f'{name} edge {edge}: output mismatch'
        assert got_in == bool(not reset and valid and expected_in_ready), f'{name} edge {edge}: input transfer mismatch'
        assert got_out == bool(not reset and queue and ready), f'{name} edge {edge}: output transfer mismatch'
        if reset:
            aborted += len(queue)
            queue.clear()
            assert next_data == old_data, f'{name} edge {edge}: reset changed data register'
        else:
            if got_out:
                delivered.append(queue.popleft())
            if got_in:
                # Arithmetic oracle, independent of candidate transition code.
                queue.append(255 - word)
                accepted += 1
        assert next_pending == bool(queue), f'{name} edge {edge}: occupancy mismatch'
        if queue:
            assert next_data == queue[0], f'{name} edge {edge}: next data mismatch'
        assert accepted == len(delivered) + aborted + len(queue), f'{name} edge {edge}: balance mismatch'
        waiting = word if valid and not expected_in_ready and not reset else None
        pending, data = next_pending, next_data
    assert delivered == EXPECTED[name], f'{name}: output trace mismatch'
    assert not queue, f'{name}: outstanding transaction at end'
    return accepted, delivered, aborted


def main():
    for name in TRACES:
        accepted, delivered, aborted = check(name)
        print(f'{name}: accepted={accepted}, outputs={[f"{v:02X}" for v in delivered]}, aborted={aborted}')
    for name, fault, expected in [
        ('T02_T03', 'stall', 'T02_T03 edge 1: next data mismatch'),
        ('T02_T03', 'exchange', 'T02_T03 edge 3: occupancy mismatch'),
        ('T04', 'reset', 'T04 edge 1: input transfer mismatch'),
    ]:
        try:
            check(name, fault)
        except AssertionError as exc:
            if str(exc) != expected:
                raise AssertionError(f'unexpected {fault} fault failure: {exc}') from exc
            print(f'PASS: {fault} mutation detected: {exc}')
        else:
            raise AssertionError(f'{fault} mutation escaped')
    print('PASS: 18 directed edges; transaction queue and three expected fault witnesses; Python host only')


if __name__ == '__main__':
    main()
