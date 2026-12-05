#!/usr/bin/env python3
"""Run documented LP-01 host checks and validate expected diagnostic outcomes."""

import argparse
from dataclasses import dataclass, replace
from pathlib import Path
import subprocess
import sys


EXAMPLES = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Check:
    name: str
    file: str
    args: tuple
    exitcode: int
    markers: tuple


CHECKS = (
    Check('LP-01 transitions and trace', 'lehrprojekt/pruefung.py', (), 0,
          ('PASS: 1048576 binary transitions and 6 trace edges; host model only',)),
    Check('LP-01 stall mutation', 'lehrprojekt/pruefung.py', ('--inject-fault',), 1,
          ('FAIL: injected stall overwrite detected: case=(1, 237, 0, 1, 52, 0)',
           'actual=(0, 1, 237, 0, 0, True, 203)',
           'expected=(False, True, 237, False, False, True, 237)')),
    Check('LP-01 directed traces', 'lehrprojekt/zusatzfaelle.py', (), 0,
          ('PASS: 3 directed traces, 15 edges; LP-01 host model only',)),
    Check('LP-01 directed stall mutation', 'lehrprojekt/zusatzfaelle.py', ('--inject-fault',), 1,
          ('FAIL: single-stall edge 1: expected=(0, None, 1, 90); observed=(0, None, 1, 203)',)),
    Check('EX-011 scoreboard', 'testbench/pruefung.py', (), 0,
          ('PASS: 12 edges; accepted=5 delivered=4 aborted=2; host model only',)),
    Check('EX-011 stall mutation', 'testbench/pruefung.py', ('--inject-fault', 'stall'), 1,
          ('FAIL: edge 2: actual=Observation(in_ready=0, out_valid=1, out_data=237',
           'pending_after=1, data_after=203); expected=Observation',
           'pending_after=1, data_after=237)')),
    Check('EX-011 reset mutation', 'testbench/pruefung.py', ('--inject-fault', 'reset'), 1,
          ('FAIL: edge 0: actual=Observation(in_ready=1, out_valid=1, out_data=165',
           'accept=True, delivered=165, aborted=165',
           'accept=False, delivered=None, aborted=165')),
    Check('EX-011 replacement mutation', 'testbench/pruefung.py', ('--inject-fault', 'replace'), 1,
          ('FAIL: edge 4: actual=Observation(in_ready=1, out_valid=1, out_data=237',
           'pending_after=0, data_after=237); expected=Observation',
           'pending_after=1, data_after=203)')),
    Check('EX-011 fall-through mutation', 'testbench/pruefung.py', ('--inject-fault', 'fallthrough'), 1,
          ('FAIL: edge 1: actual=Observation(in_ready=1, out_valid=1, out_data=237',
           'expected=Observation(in_ready=1, out_valid=0, out_data=None')),
    Check('EX-012 coverage', 'coverage/pruefung.py', (), 0,
          ('PASS: 6/6 bins;', '3/3 property checks; host model only')),
    Check('EX-012 stall mutation', 'coverage/pruefung.py', ('--inject-fault', 'stall'), 1,
          ('FAIL: edge 2: stall expected valid/ED, observed 1/CB',)),
    Check('EX-012 data mutation', 'coverage/pruefung.py', ('--inject-fault', 'data'), 1,
          ('FAIL: edge 1: expected data ED, observed 12',)),
    Check('EX-012 coverage gap demonstration', 'coverage/pruefung.py', ('--demonstrate-gap',), 0,
          ('GAP: 6/6 bins, 3/3 property checks; edge 1 data expected ED, observed 12;',)),
    Check('EX-013 corrected trace', 'debugging/pruefung.py', (), 0,
          ('PASS: 6 expected edges; corrected Python host model only',)),
    Check('EX-013 stall mutation', 'debugging/pruefung.py', ('--inject-fault',), 1,
          ('FAIL: earliest difference edge 2; expected=Result',
           'pending_after=1, data_after=237); observed=Result',
           'pending_after=1, data_after=203)')),
    Check('EX-014 finite comparison', 'formal/pruefung.py', (), 0,
          ('transitions=64 differences=0', 'depth=2 prefixes=272 reachable_states=4 differing_prefixes=0')),
    Check('EX-014 full stall mutation', 'formal/pruefung.py', ('--inject-fault', 'stall'), 1,
          ('transitions=64 differences=2', 'depth=2 prefixes=272 reachable_states=4 differing_prefixes=4')),
    Check('EX-014 bounded depth 1', 'formal/pruefung.py',
          ('--bounded-only', '--inject-fault', 'stall', '--depth', '1'), 0,
          ('depth=1 prefixes=16 reachable_states=3 differing_prefixes=0',
           'bounded result is not an unbounded proof')),
    Check('EX-014 bounded depth 2', 'formal/pruefung.py',
          ('--bounded-only', '--inject-fault', 'stall', '--depth', '2'), 1,
          ('depth=2 prefixes=272 reachable_states=4 differing_prefixes=4', 'shortest counterexample:')),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test-failure', action='store_true',
                        help='intentionally invalidate one expected marker to test failure propagation')
    args = parser.parse_args()
    checks = list(CHECKS)
    if args.self_test_failure:
        print('SELF-TEST: intentionally invalidating one expected result marker')
        checks[0] = replace(checks[0], markers=('INTENTIONALLY ABSENT RESULT MARKER',))
    failures = 0
    for check in checks:
        command = [sys.executable, str(EXAMPLES / check.file), *check.args]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as error:
            failures += 1
            print(f'FAIL: {check.name}: execution error or timeout: {error}')
            continue
        missing = [marker for marker in check.markers if marker not in result.stdout]
        if result.returncode != check.exitcode or missing:
            failures += 1
            print(f'FAIL: {check.name}: expected exit={check.exitcode}, observed exit={result.returncode}; '
                  f'missing markers={missing}')
            if result.stdout:
                print('  stdout:', result.stdout.strip())
            if result.stderr:
                print('  stderr:', result.stderr.strip())
        else:
            print(f'PASS: {check.name} (expected exit {check.exitcode})')
    if failures:
        print(f'FAIL: {failures}/{len(checks)} regression checks; host models only')
        return 1
    print(f'PASS: {len(checks)}/{len(checks)} regression checks; host models only')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
