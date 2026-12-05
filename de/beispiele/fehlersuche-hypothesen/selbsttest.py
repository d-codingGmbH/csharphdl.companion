#!/usr/bin/env python3
"""Check EX-063 diagnostics and strict recorded replay of all three cases."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PROGRAM = Path(__file__).with_name('pruefung.py')
EXPECTED = ('phase: early=invalid stable=ED expected=ED diagnosis=early-observation\n'
            'data: early=invalid stable=EC expected=ED diagnosis=data-bit0\n'
            'reset-monitor: expected-transfers=0/0 monitor=1/1 diagnosis=reset-not-qualified\n'
            'PASS: EX-063 three finite Python host experiments; no HDL execution\n')


def invoke(*args):
    return subprocess.run([sys.executable, str(PROGRAM), *map(str, args)],
                          capture_output=True, text=True, check=False)


def expect_pass(result):
    if (result.returncode, result.stdout, result.stderr) != (0, EXPECTED, ''):
        raise AssertionError((result.returncode, result.stdout, result.stderr))


def main():
    expect_pass(invoke())
    with TemporaryDirectory(prefix='ex063-') as directory:
        path = Path(directory) / 'trace.json'
        expect_pass(invoke('--record', path))
        expect_pass(invoke('--replay', path))
        record = json.loads(path.read_text(encoding='utf-8'))
        record['cases'][0]['input'] = 0x13
        path.write_text(json.dumps(record), encoding='utf-8')
        rejected = invoke('--replay', path)
        if rejected.returncode == 0 or 'record differs' not in rejected.stderr:
            raise AssertionError('modified trace was not rejected')
    print('PASS: exact three diagnoses, record/replay and altered-record rejection')


if __name__ == '__main__':
    main()
