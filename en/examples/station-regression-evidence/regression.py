#!/usr/bin/env python3
"""EX-067: verify exact exit statuses and outputs of six host cases and mutations."""
import argparse
from pathlib import Path
import subprocess
import sys

RUNNER = Path(__file__).with_name('case.py')
NEGATIVE = {
 'LP-T01': 'FAIL case=LP-T01 trace=values edge=0 field=next-data expected=255 actual=0',
 'LP-T02': 'FAIL case=LP-T02 trace=stall edge=0 field=next-data expected=237 actual=203',
 'LP-T03': 'FAIL case=LP-T03 trace=exchange edge=0 field=next-valid expected=1 actual=0',
 'LP-T04': 'FAIL case=LP-T04 trace=reset edge=0 field=in expected=0 actual=1',
 'LP-T05': 'FAIL case=LP-T05 trace=throughput edge=1 field=in expected=1 actual=0',
 'LP-T06': 'FAIL case=LP-T06 trace=zero-stall-reset edge=0 field=next-valid expected=0 actual=1',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test-failure', action='store_true', help='deliberately alter one expected diagnostic')
    args = parser.parse_args()
    bad = 0
    for case, negative in NEGATIVE.items():
        for inject in (False, True):
            command = [sys.executable, str(RUNNER), '--case', case]
            if inject:
                command.append('--fault')
            result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=10)
            count = 3 if case == 'LP-T06' else 1
            expected = negative if inject else f'PASS case={case} traces={count} host-only'
            if args.self_test_failure and case == 'LP-T02' and inject:
                expected += ' deliberately-wrong'
            ok = result.returncode == (1 if inject else 0) and result.stdout == expected + '\n' and result.stderr == ''
            if not ok:
                bad += 1
                print(f'FAIL regression case={case} fault={int(inject)} exit={result.returncode} expected-exit={1 if inject else 0}')
            else:
                print(f'PASS regression case={case} fault={int(inject)}')
    if bad:
        print(f'FAIL: {bad}/12 host regression checks')
        return 1
    print('PASS: 12/12 host regression checks; no HDL execution')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
