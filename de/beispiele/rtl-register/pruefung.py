#!/usr/bin/env python3
"""Check the EX-007 binary host reference, not the pseudocode or an HDL design."""

import argparse


def reference(count, reset, enable, *, wrong_priority=False):
    if wrong_priority and enable:
        return (count + 1) % 6 if count < 6 else 0
    if reset or count >= 6:
        return 0
    if enable:
        return (count + 1) % 6
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inject-fault", action="store_true")
    args = parser.parse_args()
    if args.inject_fault:
        actual = reference(1, 1, 1, wrong_priority=True)
        if actual != 0:
            print(f"FAIL: reset and enable produced {actual}, expected 0")
            return 1
        raise AssertionError("injected priority error was not detected")

    # Independent explicit expectations indexed by old count, including 6 and 7.
    hold = (0, 1, 2, 3, 4, 5, 0, 0)
    advance = (1, 2, 3, 4, 5, 0, 0, 0)
    cases = 0
    for count in range(8):
        for reset in (0, 1):
            for enable in (0, 1):
                expected = 0 if reset else (advance if enable else hold)[count]
                actual = reference(count, reset, enable)
                if actual != expected:
                    raise AssertionError((count, reset, enable, actual, expected))
                cases += 1
    print(f"PASS: {cases} counter transitions; host reference only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
