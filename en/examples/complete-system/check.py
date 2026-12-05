#!/usr/bin/env python3
"""EX-031 bounded binary system model: no HDL, EDA, STA, or CDC execution."""
import argparse

# (reset, in_valid, input byte, out_ready), sampled at the active edge.
STIMULUS = (
    (1, 1, 0x10, 1), (0, 1, 0x12, 0), (0, 1, 0x34, 0),
    (0, 1, 0x56, 0), (0, 1, 0x56, 0), (0, 1, 0x56, 1),
    (0, 1, 0x78, 1), (1, 1, 0x9A, 1), (0, 1, 0xA5, 1),
    (0, 0, 0x00, 1),
)
# Hand-derived: (in_ready, out_valid, out_data-or-None, take_in, take_out,
# logical queued output words after edge).
EXPECTED = (
    (1, 0, None, 0, 0, ()), (1, 0, None, 1, 0, (0xED,)),
    (1, 1, 0xED, 1, 0, (0xED, 0xCB)),
    (0, 1, 0xED, 0, 0, (0xED, 0xCB)),
    (0, 1, 0xED, 0, 0, (0xED, 0xCB)),
    (1, 1, 0xED, 1, 1, (0xCB, 0xA9)),
    (1, 1, 0xCB, 1, 1, (0xA9, 0x87)),
    (1, 1, 0xA9, 0, 0, ()),
    (1, 0, None, 1, 0, (0x5A,)), (1, 1, 0x5A, 0, 1, ()),
)


class Ring:
    """Two storage slots and a head index, distinct from reference queue."""
    def __init__(self, defect):
        self.slots = [0, 0]
        self.head = 0
        self.count = 0
        self.defect = defect

    def values(self):
        return tuple(self.slots[(self.head + i) % 2] for i in range(self.count))

    def edge(self, reset, valid, data, ready):
        in_ready = int(self.count < 2 or ready)
        out_valid = int(self.count > 0)
        out_data = self.slots[self.head] if out_valid else None
        real_reset = bool(reset and self.defect != "reset")
        take_in = int(not real_reset and valid and in_ready)
        take_out = int(not real_reset and out_valid and ready)
        was_full = self.count == 2
        if real_reset:
            self.count = 0
        else:
            if take_out:
                self.head = (self.head + 1) % 2
                self.count -= 1
            if take_in and not (self.defect == "replacement" and was_full and take_out):
                self.slots[(self.head + self.count) % 2] = data ^ 0xFF
                self.count += 1
            if self.defect == "stall" and out_valid and not ready and valid and not in_ready:
                self.slots[self.head] = data ^ 0xFF
        return (in_ready, out_valid, out_data, take_in, take_out, self.values())


def check(label, got, expected):
    if got != expected:
        print(f"FAIL: {label}: got {got!r}, expected {expected!r}")
        return False
    print(f"PASS: {label}: {got!r}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", choices=("stall", "reset", "replacement", "timing"))
    args = parser.parse_args()
    dut = Ring(args.fault)
    queue = []
    accepted, delivered, aborted = [], [], []
    previous_stalled_input = previous_stalled_output = None
    valid = True
    for edge, ((reset, in_valid, data, ready), want) in enumerate(zip(STIMULUS, EXPECTED)):
        got = dut.edge(reset, in_valid, data, ready)
        in_ready, out_valid, out_data, take_in, take_out, post = got
        data_label = f"{out_data:02X}" if out_data is not None else "--"
        print(f"edge {edge}: reset={reset} in={in_valid}/{data:02X} in_ready={in_ready} "
              f"out={out_valid}/{data_label} out_ready={ready} transfers={take_in}/{take_out} "
              f"post={[f'{v:02X}' for v in post]}")
        # Verify the sender and output holds against preceding stalled observations.
        if not reset and previous_stalled_input is not None:
            valid &= check(f"edge {edge} sender holds", (in_valid, data), (1, previous_stalled_input))
        if not reset and previous_stalled_output is not None:
            valid &= check(f"edge {edge} output holds", (out_valid, out_data), (1, previous_stalled_output))
        if reset:
            valid &= check(f"edge {edge} reset suppresses transfers", (take_in, take_out), (0, 0))
            aborted.extend(queue)
            queue.clear()
        else:
            valid &= check(f"edge {edge} transfers", (take_in, take_out),
                           (int(bool(in_valid and in_ready)), int(bool(out_valid and ready))))
            valid &= check(f"edge {edge} output order", (out_valid, out_data),
                           (1, queue[0]) if queue else (0, None))
            if take_out and queue:
                delivered.append(queue.pop(0))
            if take_in:
                accepted.append(data)
                queue.append(data ^ 0xFF)
        valid &= check(f"edge {edge} scoreboard", post, tuple(queue))
        valid &= check(f"edge {edge} fixture", got, want)
        previous_stalled_input = data if not reset and in_valid and not in_ready else None
        previous_stalled_output = out_data if not reset and out_valid and not ready else None
    valid &= check("accepted inputs", accepted, [0x12, 0x34, 0x56, 0x78, 0xA5])
    valid &= check("delivered results", delivered, [0xED, 0xCB, 0x5A])
    valid &= check("reset-aborted results", aborted, [0xA9, 0x87])
    # Fictitious single register-to-register setup path, exact integer ps.
    budget_ps, clkq_ps, setup_ps = 8000, 1000, 1000
    data_ps = 7000 if args.fault == "timing" else 5000
    total_ps = clkq_ps + data_ps + setup_ps
    valid &= check("illustrative path total/slack ps", (total_ps, budget_ps - total_ps), (7000, 1000))
    if valid:
        print("PASS: EX-031 bounded host system and illustrative arithmetic; host model only")
        return 0
    print("FAIL: EX-031 bounded host system or illustrative arithmetic")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
