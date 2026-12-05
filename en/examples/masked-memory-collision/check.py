#!/usr/bin/env python3
"""Finite host model and independent, manually derived oracle for EX-094."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Step:
    reset: int = 0
    read: int = 0
    ra: int = 0
    write: int = 0
    wa: int = 0
    value: int = 0
    mask: int = 0

STEPS = [Step(reset=1), Step(read=1, ra=0),
         Step(read=1, ra=1, write=1, wa=1, value=0xA5, mask=1),
         Step(read=1, ra=1),
         Step(read=1, ra=2, write=1, wa=1, value=0xA0, mask=2),
         Step(read=1, ra=1),
         Step(write=1, wa=3, value=0xF0, mask=2),
         Step(read=1, ra=3, write=1, wa=3, value=0, mask=0),
         Step(reset=1, read=1, ra=1, write=1, wa=3, value=0, mask=3),
         Step(read=1, ra=3)]
# Derived manually: cells after each edge. Input fixture is not a power-on guarantee.
CELLS = [(0x12,0x34,0x56,0x78), (0x12,0x34,0x56,0x78),
         (0x12,0x35,0x56,0x78), (0x12,0x35,0x56,0x78),
         (0x12,0xA5,0x56,0x78), (0x12,0xA5,0x56,0x78),
         (0x12,0xA5,0x56,0xF8), (0x12,0xA5,0x56,0xF8),
         (0x12,0xA5,0x56,0xF8), (0x12,0xA5,0x56,0xF8)]
OUTPUTS = {'old': [0,0x12,0x34,0x35,0x56,0xA5,0xA5,0xF8,0,0xF8],
           'new': [0,0x12,0x35,0x35,0x56,0xA5,0xA5,0xF8,0,0xF8],
           'hold':[0,0x12,0x12,0x35,0x56,0xA5,0xA5,0xF8,0,0xF8]}

def run(mode, defect=False):
    mem = [0x12,0x34,0x56,0x78]  # Explicit test fixture; not reset.
    output = 0x99                    # Deliberately arbitrary before reset.
    trace = []
    for s in STEPS:
        if s.reset:
            output = 0
        else:
            active_write = bool(s.write and s.mask)
            old = mem[s.wa]
            merged = old
            if s.mask & 1:
                merged = (merged & 0xF0) | (s.value & 0x0F)
            if s.mask & 2:
                merged = (merged & 0x0F) | (s.value & 0xF0)
            if defect and active_write:
                merged = s.value  # Deliberate defect: ignores the mask.
            if s.read:
                collision = active_write and s.ra == s.wa
                if not collision or mode == 'old':
                    output = mem[s.ra]
                elif mode == 'new':
                    output = merged
                # hold: output retains previous value
            if active_write:
                mem[s.wa] = merged
        trace.append((output, tuple(mem)))
    return trace

def check(mode, trace):
    for edge, ((out, cells), expected_cells, expected_out) in enumerate(
            zip(trace, CELLS, OUTPUTS[mode], strict=True)):
        if (out, cells) != (expected_out, expected_cells):
            raise AssertionError(f'{mode} edge {edge}: output={out:02X}, memory={cells}; '
                                 f'expected output={expected_out:02X}, memory={expected_cells}')

for mode in OUTPUTS:
    check(mode, run(mode))
    try:
        check(mode, run(mode, defect=True))
    except AssertionError as exc:
        print(f'expected masked-write defect detected: {exc}')
    else:
        raise SystemExit(f'defect was not detected for {mode}')
print('PASS: EX-094 documented finite host traces; three mask defects detected; no HDL executed')
