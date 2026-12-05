#!/usr/bin/env python3
"""Ideal discrete reset-release profile, not physical RDC verification."""
from dataclasses import dataclass

if not __debug__:
    raise SystemExit("Run without -O so host assertions remain active")

@dataclass
class Domain:
    first: int = 0
    second: int = 0
    def tick(self, external_n, immediate_fault=False):
        old_first = self.first
        if not external_n:
            self.first, self.second = 0, 0
        else:
            self.first = 1
            self.second = self.first if immediate_fault else old_first
    def assert_reset(self):
        self.first, self.second = 0, 0


def run(immediate_fault=False):
    a, b = Domain(1, 1), Domain(1, 1)  # arbitrary test state, no power-on promise
    external_n = 0
    trace = []
    events = [(0,'assert'), (5,'release'), (6,'A'), (8,'B'),
              (10,'A'), (12,'B'), (13,'assert')]
    for time, event in events:
        if event == 'assert':
            external_n = 0
            a.assert_reset(); b.assert_reset()
        elif event == 'release':
            external_n = 1
        else:
            (a if event == 'A' else b).tick(external_n, immediate_fault)
        trace.append((time, a.first, a.second, b.first, b.second))
    return trace

expected = [(0,0,0,0,0),(5,0,0,0,0),(6,1,0,0,0),(8,1,0,1,0),
            (10,1,1,1,0),(12,1,1,1,1),(13,0,0,0,0)]
assert run() == expected
bad = run(immediate_fault=True)
assert bad[2] != expected[2] and bad[2] == (6,1,1,0,0)
# An unreleased stage remains reset without clocks; a released stage stays released.
stopped, released = Domain(), Domain(1, 1)
assert stopped.second == 0 and released.second == 1
print('PASS: 7 timed actions, separate release A10/B12, reassertion and stopped clocks')
print('Faulty immediate stage update detected at A6; no HDL or physical analysis.')
