#!/usr/bin/env python3
"""EX-027: deterministic digital sampling illustration; not a CDC or hardware check."""
import argparse

# Independent hand-derived expected pairs, transcribed from sollwerte.md.
TIMES = (2, 6, 10, 14, 18, 22, 26, 30)
LEVEL_EXPECTED = ((0, 0), (1, 0), (1, 1), (1, 1),
                  (1, 1), (0, 1), (0, 0), (0, 0))
PULSE_EXPECTED = ((0, 0),) * 8


def sample(name, signal, expected, cascade_defect):
    first, second = 0, 0
    success = True
    print(f"{name}: time input stage1 stage2 expected")
    for time, want in zip(TIMES, expected):
        value = signal(time)
        old_first = first
        first = value
        second = first if cascade_defect else old_first
        actual = (first, second)
        print(f"{time:>2}   {value}     {first}      {second}     {want}")
        if actual != want:
            print(f"FAIL: {name} at t={time}: got {actual}, expected {want}")
            success = False
    return success


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--defekt", choices=("kaskade",), help="inject same-edge cascade defect")
    args = parser.parse_args()
    defect = args.defekt == "kaskade"
    level_ok = sample("level", lambda t: int(3 <= t < 19), LEVEL_EXPECTED, defect)
    pulse_ok = sample("pulse", lambda t: int(7 <= t < 9), PULSE_EXPECTED, defect)
    if not (level_ok and pulse_ok):
        print("FAIL: EX-027 digital trace differs from expected; host model only")
        return 1
    print("PASS: EX-027 level trace matches and short pulse is missed; host model only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
