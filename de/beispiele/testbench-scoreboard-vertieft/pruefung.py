#!/usr/bin/env python3
"""Host-only LP-01 teaching model and transaction-based scoreboard."""
from collections import deque
import random

SEED = 481516

class Device:
    def __init__(self, fault=None):
        self.pending = False
        self.data = 0
        self.fault = fault

    def ports(self, ready):
        if self.fault == 'stuck':
            return (False, False, self.data)
        return (not self.pending or bool(ready), self.pending, self.data)

    def edge(self, reset, valid, data, ready):
        in_ready, out_valid, _ = self.ports(ready)
        if reset:
            if self.fault != 'reset':
                self.pending = False
            return
        accept = bool(valid and in_ready)
        emit = bool(out_valid and ready)
        if self.fault == 'stall' and self.pending and not ready and valid:
            self.data = data ^ 0xff
            return
        if accept:
            self.data = data if self.fault == 'data' else data ^ 0xff
            self.pending = True
        elif emit:
            self.pending = False

class VerificationFailure(AssertionError):
    pass

class Scoreboard:
    def __init__(self):
        self.expected = deque()
        self.aborted = 0
        self.accepted = 0
        self.emitted = 0
        self.hold = None

    def observe(self, cycle, reset, valid, data, ready, in_ready, out_valid, out_data):
        ctx = f'seed={SEED} cycle={cycle} reset={int(reset)} in_valid={int(valid)} in_data={data:02X} in_ready={int(in_ready)} out_valid={int(out_valid)} out_data={out_data:02X} out_ready={int(ready)} queue={[f"{x:02X}" for x in self.expected]}'
        # Expected interface control is derived from the transaction queue,
        # not from the device's hidden pending state.
        expected_valid = bool(self.expected)
        expected_ready = not expected_valid or bool(ready)
        if not reset and bool(in_ready) != expected_ready:
            raise VerificationFailure(f'READY: expected={int(expected_ready)} observed={int(in_ready)}; {ctx}')
        if not reset and bool(out_valid) != expected_valid:
            raise VerificationFailure(f'VALID: expected={int(expected_valid)} observed={int(out_valid)}; {ctx}')
        # The previous stall obligation ends when reset is asserted this edge.
        if not reset and self.hold is not None and (not out_valid or out_data != self.hold):
            raise VerificationFailure(f'STALL: expected={self.hold:02X} observed={out_data:02X}; {ctx}')
        if reset:
            self.aborted += len(self.expected)
            self.expected.clear()
            self.hold = None
            return
        # Output uses the queue as it existed before this edge; no bypass.
        if out_valid and ready:
            if not self.expected:
                raise VerificationFailure(f'UNEXPECTED_OUTPUT: {ctx}')
            expected = self.expected.popleft()
            if out_data != expected:
                raise VerificationFailure(f'DATA: expected={expected:02X} observed={out_data:02X}; {ctx}')
            self.emitted += 1
        if valid and in_ready:
            # 255 - x is an independently expressed 8-bit complement.
            self.expected.append(255 - data)
            self.accepted += 1
        self.hold = out_data if out_valid and not ready else None

# A stalled offered word remains stable through its transfer or reset.
DIRECTED = [
    (1, 0, 0x00, 0),
    (0, 1, 0x12, 0),
    (0, 1, 0x34, 0),
    (0, 1, 0x34, 1),
    (0, 0, 0x00, 1),
    (0, 1, 0x56, 1),
    (1, 0, 0x00, 1),
    (0, 0, 0x00, 1),
    (0, 1, 0x00, 1),
    (0, 0, 0x00, 1),
]

def execute(fault=None, count=500):
    device = Device(fault)
    board = Scoreboard()
    rng = random.Random(SEED)
    offered = None
    trace = []
    for cycle in range(len(DIRECTED) + count + 2):
        if cycle < len(DIRECTED):
            reset, valid, data, ready = DIRECTED[cycle]
        elif cycle >= len(DIRECTED) + count:
            reset, valid, data, ready = 0, 0, 0, 1
        else:
            reset = rng.randrange(25) == 0
            ready = rng.randrange(2)
            if offered is None and rng.randrange(2):
                offered = rng.randrange(256)
            valid = offered is not None
            data = offered if valid else 0
        in_ready, out_valid, out_data = device.ports(ready)
        board.observe(cycle, reset, valid, data, ready, in_ready, out_valid, out_data)
        trace.append((int(reset), int(valid), data, int(ready), int(in_ready), int(out_valid), out_data, tuple(board.expected), board.accepted, board.emitted, board.aborted))
        device.edge(reset, valid, data, ready)
        if cycle >= len(DIRECTED) and (reset or (valid and in_ready)):
            offered = None
    assert not board.expected, f'undrained queue: {list(board.expected)}'
    assert board.accepted == board.emitted + board.aborted
    # These hand-calculated directed checkpoints also reject a zero-traffic pass.
    expected_prefix = [
        ((), 0, 0, 0), ((0xED,), 1, 0, 0), ((0xED,), 1, 0, 0),
        ((0xCB,), 2, 1, 0), ((), 2, 2, 0), ((0xA9,), 3, 2, 0),
        ((), 3, 2, 1), ((), 3, 2, 1), ((0xFF,), 4, 2, 1),
        ((), 4, 3, 1),
    ]
    assert [(row[7], row[8], row[9], row[10]) for row in trace[:10]] == expected_prefix
    return board, trace


def main():
    b, trace = execute()
    print(f'PASS seed={SEED}: accepted={b.accepted} emitted={b.emitted} aborted={b.aborted}')
    for fault, category in [('stall', 'STALL:'), ('data', 'DATA:'), ('reset', 'VALID:'), ('stuck', 'READY:')]:
        try:
            execute(fault)
        except VerificationFailure as exc:
            message = str(exc)
            if not message.startswith(category):
                raise AssertionError(f'{fault}: wrong failure: {message}') from exc
            print(f'EXPECTED {fault}: {message}')
        else:
            raise AssertionError(f'{fault}: mutation was not detected')
    # The same seed and source produce the same counts on a second run.
    b2, trace2 = execute()
    assert trace == trace2, 'same seed did not reproduce complete input and observation trace'
    assert (b.accepted, b.emitted, b.aborted) == (b2.accepted, b2.emitted, b2.aborted)
    print('PASS deterministic repetition and mutation diagnoses')

if __name__ == '__main__':
    main()
