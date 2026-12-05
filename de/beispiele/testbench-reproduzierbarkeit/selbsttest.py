#!/usr/bin/env python3
"""Check exact positive, negative and recorded/replayed host outcomes for EX-059."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

PROGRAM = Path(__file__).with_name("pruefung.py")
PASS = "PASS profile=lcg32-v1 seed=7 words=8 drained=1\n"
FAIL = ("FAIL profile=lcg32-v1 seed=7 edge=2 reset=0 in_valid=1 in_ready=1 "
        "out_valid=1 out_ready=1 expected=C2 actual=C3\n")


def run(*args):
    return subprocess.run([sys.executable, str(PROGRAM), *map(str, args)],
                          text=True, capture_output=True, check=False)


def expect(result, code, output):
    if result.returncode != code or result.stdout != output or result.stderr:
        raise AssertionError((result.returncode, result.stdout, result.stderr))


def main():
    expect(run(), 0, PASS)
    expect(run("--fault"), 1, FAIL)
    with TemporaryDirectory(prefix="ex059-") as directory:
        path = Path(directory) / "record.json"
        expect(run("--fault", "--record", path), 1, FAIL)
        expect(run("--replay", path), 1, FAIL)
        expect(run("--record", path), 0, PASS)
        expect(run("--replay", path), 0, PASS)
    print("PASS: EX-059 exact normal, fault and recorded replay outcomes")


if __name__ == "__main__":
    main()
