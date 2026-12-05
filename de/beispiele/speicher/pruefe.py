#!/usr/bin/env python3
"""EX-028 synchronous teaching models, not HDL or hardware measurements."""
import argparse

INITIAL = (0x12, 0x34, 0x56, 0x78)
ROM_CONTENTS = (0xC3, 0x5A, 0x00, 0xFF)


class Ram:
    def __init__(self, mode, defect=False):
        self.memory = list(INITIAL)
        self.output = 0
        self.mode = mode
        self.defect = defect

    def tick(self, re=False, ra=0, we=False, wa=0, data=0):
        if (re and not 0 <= ra < 4) or (we and not 0 <= wa < 4):
            raise ValueError("enabled RAM address outside 0..3")
        if we and not 0 <= data <= 0xFF:
            raise ValueError("write data outside 0..255")
        old_value = self.memory[ra] if re else None
        collision = re and we and ra == wa
        if re:
            if collision and (self.mode == "write-first" or
                              (self.mode == "read-first" and self.defect)):
                self.output = data
            elif not (collision and self.mode == "no-change"):
                self.output = old_value
        if we:
            self.memory[wa] = data
        return self.output


class Rom:
    def __init__(self):
        self.output = 0

    def tick(self, re=False, ra=0):
        if re and not 0 <= ra < 4:
            raise ValueError("enabled ROM address outside 0..3")
        if re:
            self.output = ROM_CONTENTS[ra]
        return self.output


def check(label, actual, expected):
    if actual != expected:
        print(f"FAIL: {label}: got {actual!r}, expected {expected!r}")
        return False
    print(f"PASS: {label}: {actual!r}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--defekt", choices=("read-first", "timing"), help="inject a collision or illustrative timing defect")
    args = parser.parse_args()
    results = []
    for mode, collision_output in (("read-first", 0x34), ("write-first", 0xA5), ("no-change", 0x12)):
        ram = Ram(mode, defect=args.defekt == "read-first")
        # Expected outputs and complete memories are independent hand-derived fixtures.
        steps = (
            ("read 0", dict(re=True, ra=0), 0x12, (0x12, 0x34, 0x56, 0x78)),
            ("collision 1", dict(re=True, ra=1, we=True, wa=1, data=0xA5), collision_output, (0x12, 0xA5, 0x56, 0x78)),
            ("read 1", dict(re=True, ra=1), 0xA5, (0x12, 0xA5, 0x56, 0x78)),
            ("read 0 write 2", dict(re=True, ra=0, we=True, wa=2, data=0x9B), 0x12, (0x12, 0xA5, 0x9B, 0x78)),
            ("disabled read write 3", dict(re=False, ra=4, we=True, wa=3, data=0xE1), 0x12, (0x12, 0xA5, 0x9B, 0xE1)),
            ("read 3", dict(re=True, ra=3), 0xE1, (0x12, 0xA5, 0x9B, 0xE1)),
        )
        for label, arguments, want_output, want_memory in steps:
            got = ram.tick(**arguments)
            results.append(check(f"RAM {mode} {label}", (got, tuple(ram.memory)), (want_output, want_memory)))
        before = (ram.output, tuple(ram.memory))
        try:
            ram.tick(re=True, ra=4, we=True, wa=0, data=0xCC)
        except ValueError:
            results.append(check(f"RAM {mode} invalid read leaves state unchanged", (ram.output, tuple(ram.memory)), before))
        else:
            print(f"FAIL: RAM {mode} invalid read was accepted")
            results.append(False)
        try:
            ram.tick(re=True, ra=0, we=True, wa=4, data=0xCC)
        except ValueError:
            results.append(check(f"RAM {mode} invalid write leaves state unchanged", (ram.output, tuple(ram.memory)), before))
        else:
            print(f"FAIL: RAM {mode} invalid write was accepted")
            results.append(False)
    rom = Rom()
    for label, arguments, expected in (
        ("read 2", dict(re=True, ra=2), 0x00),
        ("read 3", dict(re=True, ra=3), 0xFF),
        ("disabled", dict(re=False, ra=4), 0xFF),
    ):
        results.append(check(f"ROM {label}", rom.tick(**arguments), expected))
    try:
        rom.tick(re=True, ra=4)
    except ValueError:
        results.append(check("ROM invalid read leaves output unchanged", rom.output, 0xFF))
    else:
        print("FAIL: ROM invalid read was accepted")
        results.append(False)
    # Illustrative arithmetic only: independent expected values, integer ps.
    # This is not a timing analyzer or a real implementation report.
    results.append(check("32 data bits", 4 * 8, 32))
    results.append(check("register realization bits without overhead", 4 * 8 + 8, 40))
    budget_ps = 3000
    paths = (
        ("combinational", (2000, 1500, 500), (4000, -1000)),
        ("registered partial path", (1000, 1800 if args.defekt == "timing" else 1000, 500), (2500, 500)),
    )
    for name, delays_ps, expected in paths:
        total_ps = sum(delays_ps)
        results.append(check(f"illustrative {name} total and slack in ps",
                             (total_ps, budget_ps - total_ps), expected))
    if all(results):
        print("PASS: EX-028 RAM and ROM contracts match; host models only")
        return 0
    print("FAIL: EX-028 host model differs from expected")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
