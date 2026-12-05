#!/usr/bin/env python3
"""EX-059: deterministic Python host model and transaction oracle, not HDL."""
import argparse
import json
import sys
from pathlib import Path

PROFILE = "lcg32-v1"
A, C, MASK = 1664525, 1013904223, (1 << 32) - 1


def generate(seed, count):
    state = seed
    words = []
    for _ in range(count):
        state = (A * state + C) & MASK
        words.append(state >> 24)
    return words


def evaluate(words, fault, seed):
    # Host model begins after a conceptual reset with an empty one-word buffer.
    pending, data, expected = False, 0, None
    # Each word is offered once. out_ready=1 and reset=0 throughout this trace;
    # the final idle edge drains the last stored value.
    for edge, incoming in enumerate([*words, None], start=1):
        in_valid = incoming is not None
        out_valid, out_data, out_ready = pending, data, 1
        in_ready = int(not pending or out_ready)
        accept_out = out_valid and out_ready
        accept_in = in_valid and in_ready
        if accept_out:
            if expected is None or out_data != expected:
                expected_text = "none" if expected is None else f"{expected:02X}"
                return (False, f"FAIL profile={PROFILE} seed={seed} edge={edge} "
                        f"reset=0 in_valid={int(in_valid)} in_ready={in_ready} "
                        f"out_valid=1 out_ready=1 expected={expected_text} actual={out_data:02X}")
            expected = None
        if accept_in:
            # Independent transaction oracle: FF minus x, not the implementation's XOR.
            expected = 255 - incoming
        # Host implementation transition, deliberately separate from scoreboard.
        if accept_in:
            data = incoming ^ (0xFE if fault else 0xFF)
            pending = True
        elif accept_out:
            pending = False
    if expected is not None or pending:
        return False, f"FAIL profile={PROFILE} seed={seed} drain=incomplete"
    return True, f"PASS profile={PROFILE} seed={seed} words={len(words)} drained=1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--fault", action="store_true")
    parser.add_argument("--record", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if args.replay:
        if args.record or args.fault or args.seed != 7 or args.count != 8:
            parser.error("replay cannot be combined with seed/count/fault/record")
        run = json.loads(args.replay.read_text(encoding="utf-8"))
        if (not isinstance(run, dict) or set(run) != {"profile", "seed", "words", "fault"}
                or run["profile"] != PROFILE or type(run["seed"]) is not int
                or not 0 <= run["seed"] <= MASK or type(run["fault"]) is not bool
                or not isinstance(run["words"], list) or not 1 <= len(run["words"]) <= 10000
                or any(type(x) is not int or not 0 <= x <= 255 for x in run["words"])):
            parser.error("invalid replay record")
        # Deliberately replay recorded words: generator changes cannot alter the trace.
        seed, words, fault = run["seed"], run["words"], run["fault"]
    else:
        if not 0 <= args.seed <= MASK or not 1 <= args.count <= 10000:
            parser.error("seed must be 0..4294967295 and count 1..10000")
        seed, words, fault = args.seed, generate(args.seed, args.count), args.fault
        if args.record:
            args.record.write_text(json.dumps({"profile": PROFILE, "seed": seed,
                                 "words": words, "fault": fault}, indent=2) + "\n", encoding="utf-8")
    ok, message = evaluate(words, fault, seed)
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
