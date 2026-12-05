#!/usr/bin/env python3
"""LP-01 testbench example: Python host model only, not HDL execution."""

import argparse
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Edge:
    reset: int
    in_valid: int
    in_data: int
    out_ready: int


@dataclass(frozen=True)
class Observation:
    in_ready: int
    out_valid: int
    out_data: Optional[int]  # Undefined data on an invalid output is not checked.
    accept: bool
    delivered: Optional[int]
    aborted: Optional[int]
    pending_after: int
    data_after: int  # The example also specifies the retained data register.


# Inputs are held before each edge. In particular 34 remains stable across stall.
STIMULUS = (
    Edge(1, 1, 0x80, 1), Edge(0, 1, 0x12, 0),
    Edge(0, 1, 0x34, 0), Edge(0, 1, 0x34, 0),
    Edge(0, 1, 0x34, 1), Edge(0, 0, 0x00, 1),
    Edge(0, 1, 0x00, 1), Edge(0, 1, 0xFF, 1),
    Edge(1, 1, 0x56, 1), Edge(0, 1, 0xA5, 1),
    Edge(0, 0, 0x00, 1), Edge(0, 0, 0x00, 0),
)

# Hand-derived edge expectations. None means no transfer, abort, or valid output.
EXPECTED = (
    Observation(1, 1, 0xA5, False, None, 0xA5, 0, 0xA5),
    Observation(1, 0, None, True,  None, None, 1, 0xED),
    Observation(0, 1, 0xED, False, None, None, 1, 0xED),
    Observation(0, 1, 0xED, False, None, None, 1, 0xED),
    Observation(1, 1, 0xED, True,  0xED, None, 1, 0xCB),
    Observation(1, 1, 0xCB, False, 0xCB, None, 0, 0xCB),
    Observation(1, 0, None, True,  None, None, 1, 0xFF),
    Observation(1, 1, 0xFF, True,  0xFF, None, 1, 0x00),
    Observation(1, 1, 0x00, False, None, 0x00, 0, 0x00),
    Observation(1, 0, None, True,  None, None, 1, 0x5A),
    Observation(1, 1, 0x5A, False, 0x5A, None, 0, 0x5A),
    Observation(1, 0, None, False, None, None, 0, 0x5A),
)


class BufferModel:
    """An ordinary host model; deliberately distinct from a C# HDL DUT."""

    def __init__(self, fault):
        self.pending, self.data, self.fault = True, 0xA5, fault

    def edge(self, e):
        ready = not self.pending or bool(e.out_ready)
        valid = self.pending
        output = self.data if valid else None
        if self.fault == 'fallthrough' and not self.pending and e.in_valid:
            valid, output = True, e.in_data ^ 0xFF
        active = not e.reset or self.fault == 'reset'
        accept = active and bool(e.in_valid) and ready
        delivered = output if active and valid and e.out_ready else None
        aborted = self.data if e.reset and self.pending else None
        if e.reset:
            self.pending = False
        elif self.fault == 'stall' and self.pending and not e.out_ready and e.in_valid:
            self.data = e.in_data ^ 0xFF  # Defect: overwrites a stalled result.
        elif self.fault == 'replace' and self.pending and accept and delivered is not None:
            self.pending = False  # Defect: loses the new input during replacement.
        elif accept:
            self.pending, self.data = True, e.in_data ^ 0xFF
        elif delivered is not None:
            self.pending = False
        return Observation(int(ready), int(valid), output, accept, delivered,
                           aborted, int(self.pending), self.data)


class QueueOracle:
    """Reference algorithm organized around transactions, not register updates."""

    def __init__(self):
        self.queue = [0xA5]  # Explicitly established initial pending transaction.
        self.retained = 0xA5
        self.accepted = self.delivered = self.aborted = 0

    def edge(self, e):
        valid = bool(self.queue)
        ready = not valid or bool(e.out_ready)
        output = self.queue[0] if valid else None
        accept = False
        delivered = aborted = None
        if e.reset:
            if self.queue:
                aborted = self.queue.pop(0)
                self.aborted += 1
        else:
            if valid and e.out_ready:
                delivered = self.queue.pop(0)
                self.delivered += 1
            if e.in_valid and ready:
                accept = True
                self.retained = 255 - e.in_data  # Independent 8-bit complement.
                self.queue.append(self.retained)
                self.accepted += 1
        assert len(self.queue) <= 1
        return Observation(int(ready), int(valid), output, accept, delivered,
                           aborted, int(bool(self.queue)), self.retained)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inject-fault', nargs='?', const='stall', default=None,
                        choices=('stall', 'reset', 'replace', 'fallthrough'))
    args = parser.parse_args()
    model, oracle = BufferModel(args.inject_fault), QueueOracle()
    for number, (stimulus, expected) in enumerate(zip(STIMULUS, EXPECTED)):
        actual, reference = model.edge(stimulus), oracle.edge(stimulus)
        if reference != expected:
            print(f'FAIL: edge {number}: scoreboard={reference}; expected={expected}')
            return 1
        if actual != expected:
            print(f'FAIL: edge {number}: actual={actual}; expected={expected}')
            return 1
    assert len(STIMULUS) == len(EXPECTED)
    assert (oracle.accepted, oracle.delivered, oracle.aborted) == (5, 4, 2)
    assert 1 + oracle.accepted == oracle.delivered + oracle.aborted + len(oracle.queue)
    print('PASS: 12 edges; accepted=5 delivered=4 aborted=2; host model only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
