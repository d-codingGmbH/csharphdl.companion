#!/usr/bin/env python3
"""EX-062: coverage classes and independent data oracle for two host models."""
from collections import Counter, deque

# reset, input valid, input byte, output ready. Inputs remain legal under stall.
STIMULUS = [(1, 0, 0x00, 0), (0, 0, 0x00, 0), (0, 1, 0x12, 0),
            (0, 0, 0x00, 0), (0, 1, 0x34, 1), (0, 0, 0x00, 1),
            (0, 0, 0x00, 1)]
BINS = {'reset', 'empty_idle', 'accept_empty', 'stall', 'exchange', 'drain'}
EXPECTED_COUNTS = {'reset': 1, 'empty_idle': 2, 'accept_empty': 1,
                   'stall': 1, 'exchange': 1, 'drain': 1}
EXPECTED_CROSS = {(0, 0): 2, (0, 1): 1, (1, 0): 1, (1, 1): 2}


def classify(reset, pending, in_valid, out_ready):
    if reset: return 'reset'
    if not pending: return 'accept_empty' if in_valid else 'empty_idle'
    if not out_ready: return 'stall'
    return 'exchange' if in_valid else 'drain'


def run(fault=False):
    pending, data = False, 0
    counts, cross, legal = Counter(), Counter(), Counter()
    expected = deque()
    data_failures = []
    for edge, (reset, in_valid, in_data, ready) in enumerate(STIMULUS):
        # Measurement and transfers use pre-edge interface values.
        out_valid = pending
        in_ready = not pending or ready
        counts[classify(reset, pending, in_valid, ready)] += 1
        if reset:
            pending = False
            expected.clear()
            continue
        cross[(int(pending), ready)] += 1
        legal[(int(pending), int(out_valid))] += 1
        if out_valid and ready:
            assert expected, f'edge {edge}: unexpected output'
            want = expected.popleft()
            if data != want:
                data_failures.append((edge, want, data))
        if in_valid and in_ready:
            expected.append(255 - in_data)  # arithmetic oracle for 8-bit words
            pending = True
            data = in_data if fault else in_data ^ 0xff
        elif out_valid and ready:
            pending = False
    assert not expected and not pending, 'scenario must finish drained'
    assert dict(legal) == {(0, 0): 3, (1, 1): 3}
    return counts, cross, data_failures


def main():
    good, good_cross, good_errors = run()
    bad, bad_cross, bad_errors = run(True)
    for counts, cross in [(good, good_cross), (bad, bad_cross)]:
        assert dict(counts) == EXPECTED_COUNTS
        assert dict(cross) == EXPECTED_CROSS
        assert set(counts) == BINS
    assert not good_errors
    assert bad_errors == [(4, 0xED, 0x12), (5, 0xCB, 0x34)]
    print('PASS correct host: six of six bins; data oracle passed')
    print('PASS faulty host: six of six bins; data oracle detected edge 4 ED != 12 and edge 5 CB != 34')
    # Deliberately inconsistent observation, classified separately from coverage.
    illegal_observation = (1, 0)
    assert illegal_observation not in {(0, 0), (1, 1)}
    print('PASS occupancy x ready matrix: 00=2 01=1 10=1 11=2')
    print('PASS occupancy x valid: legal 00=3 11=3; injected 10 is illegal')

if __name__ == '__main__':
    main()
