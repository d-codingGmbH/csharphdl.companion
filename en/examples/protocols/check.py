#!/usr/bin/env python3
"""EX-029 bounded digital protocol exercise, not an HDL run or formal proof."""
import argparse

# reset, in_valid, in_data, out_ready; inputs stable before each active edge.
INPUTS = (
    (1, 1, 0x10, 1), (0, 1, 0x12, 0),
    (0, 1, 0x34, 0), (0, 1, 0x34, 0), (0, 1, 0x34, 0),
    (0, 1, 0x34, 1), (0, 0, 0x00, 0), (1, 1, 0x56, 1),
    (0, 1, 0x78, 1), (0, 0, 0x00, 1),
)
# Independent hand-derived pre-edge (in_ready, out_valid, out_data-or-None,
# input transfer, output transfer, post-edge pending) for each row.
EXPECTED = (
    (1, 0, None, 0, 0, 0), (1, 0, None, 1, 0, 1),
    (0, 1, 0xED, 0, 0, 1), (0, 1, 0xED, 0, 0, 1),
    (0, 1, 0xED, 0, 0, 1), (1, 1, 0xED, 1, 1, 1),
    (0, 1, 0xCB, 0, 0, 1), (1, 1, 0xCB, 0, 0, 0),
    (1, 0, None, 1, 0, 1), (1, 1, 0x87, 0, 1, 0),
)


class Buffer:
    def __init__(self, defect):
        self.pending = 0
        self.data = 0
        self.defect = defect

    def edge(self, reset, valid, data, ready):
        old_pending, old_data = self.pending, self.data
        in_ready = int(not old_pending or ready)
        out_valid = old_pending
        # Fault makes reset mistakenly take the normal transfer branch.
        effective_reset = reset and self.defect != "reset"
        input_transfer = int(not effective_reset and valid and in_ready)
        output_transfer = int(not effective_reset and out_valid and ready)
        if effective_reset:
            self.pending = 0
        elif self.defect == "replacement" and input_transfer and output_transfer:
            self.pending = 0  # erroneous loss of replacement
        elif input_transfer:
            self.pending, self.data = 1, data ^ 0xFF
        elif output_transfer:
            self.pending = 0
        elif self.defect == "stall" and out_valid and not ready and valid:
            self.data = data ^ 0xFF  # erroneous overwrite while stalled
        return (in_ready, out_valid, old_data if out_valid else None,
                input_transfer, output_transfer, self.pending)


def run(defect):
    dut = Buffer(defect)
    queue = []  # independent reference of accepted but not delivered results
    accepted, delivered, aborted = [], [], []
    previous_stalled_input = None
    previous_stalled_output = None
    for edge, ((reset, valid, data, ready), expected) in enumerate(zip(INPUTS, EXPECTED)):
        actual = dut.edge(reset, valid, data, ready)
        in_ready, out_valid, out_data, take_in, take_out, pending_after = actual
        print(f"edge {edge}: reset={reset} input={valid}/{data:02X} "
              f"ready={in_ready} output={out_valid}/"
              f"{format(out_data, '02X') if out_data is not None else '--'} out_ready={ready} "
              f"transfers={take_in}/{take_out} post_pending={pending_after}")
        if not reset and previous_stalled_input is not None:
            assert valid and data == previous_stalled_input, f"edge {edge}: sender changed held data"
        if not reset and previous_stalled_output is not None:
            assert out_valid and out_data == previous_stalled_output, f"edge {edge}: output changed while stalled"
        assert (not out_valid and not queue) or (out_valid and queue and out_data == queue[0]), \
            f"edge {edge}: output differs from reference queue"
        if reset:
            assert not take_in and not take_out, f"edge {edge}: transfer during reset"
            aborted.extend(queue)
            queue.clear()
            assert not pending_after, f"edge {edge}: reset did not empty buffer"
        else:
            assert take_in == int(bool(valid and in_ready)), f"edge {edge}: incorrect input transfer"
            assert take_out == int(bool(out_valid and ready)), f"edge {edge}: incorrect output transfer"
            if take_out:
                assert queue, f"edge {edge}: duplicate or unexpected output"
                reference = queue.pop(0)
                assert out_data == reference, f"edge {edge}: output value/order mismatch"
                delivered.append(out_data)
            if take_in:
                accepted.append(data)
                queue.append(data ^ 0xFF)
            assert len(queue) <= 1, f"edge {edge}: queue over capacity"
            assert pending_after == int(bool(queue)), f"edge {edge}: lost or duplicated transaction"
        assert actual == expected, f"edge {edge}: trace {actual!r} != {expected!r}"
        previous_stalled_input = data if not reset and valid and not in_ready else None
        previous_stalled_output = out_data if not reset and out_valid and not ready else None
    assert accepted == [0x12, 0x34, 0x78], f"accepted sequence {accepted!r}"
    assert delivered == [0xED, 0x87], f"delivered sequence {delivered!r}"
    assert aborted == [0xCB], f"reset-aborted sequence {aborted!r}"
    assert not queue, "final outstanding item"
    print("PASS: EX-029 trace, monitors and scoreboard; host model only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", choices=("stall", "reset", "replacement"))
    args = parser.parse_args()
    if not __debug__:
        print("ERROR: assertions disabled; run without Python -O")
        return 2
    try:
        run(args.fault)
    except AssertionError as error:
        print(f"FAIL: EX-029 {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
