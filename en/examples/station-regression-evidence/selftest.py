#!/usr/bin/env python3
"""EX-067: check exact aggregate exit codes and full reports."""
from pathlib import Path
import subprocess
import sys

REGRESSION = Path(__file__).with_name('regression.py')


def expected(failure):
    lines = []
    for n in range(1, 7):
        for fault in (0, 1):
            if failure and n == 2 and fault == 1:
                lines.append('FAIL regression case=LP-T02 fault=1 exit=1 expected-exit=1')
            else:
                lines.append(f'PASS regression case=LP-T{n:02} fault={fault}')
    lines.append('FAIL: 1/12 host regression checks' if failure else 'PASS: 12/12 host regression checks; no HDL execution')
    return '\n'.join(lines) + '\n'


def main():
    for failure in (False, True):
        result = subprocess.run([sys.executable, str(REGRESSION), *(['--self-test-failure'] if failure else [])],
                                text=True, capture_output=True, check=False, timeout=30)
        if (result.returncode, result.stdout, result.stderr) != (int(failure), expected(failure), ''):
            raise AssertionError((failure, result.returncode, result.stdout, result.stderr))
    print('PASS: exact aggregate success and deliberate diagnostic-mismatch failure')


if __name__ == '__main__':
    main()
