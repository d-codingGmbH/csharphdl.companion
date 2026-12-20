"""EX-197. Two elastic stereo stages, sampled just before and after each edge.

The source places the left sample in the low bits. The two lanes are signed
on input and unsigned on output. Transfers use the pre-edge sample only.
Run with Python 3.10 or later. No simulator or additional package is needed.
"""
from collections import deque


INPUTS = ("Clock", "Reset", "InValid", "OutReady", "Data")
PINS = (*INPUTS, "InReady", "OutValid", "Value")


def bound(width):
    if type(width) is not int or width not in (8, 16):
        raise ValueError("expected 8 or 16 bits per lane")
    return 1 << (width - 1)


def stimulus(width):
    """Fixed offers, including repeated blocked inputs and invalid bubbles."""
    b = bound(width)
    held = (-11, 12)
    high = (b - 1, b - 1)
    offers = [
        # 0..7. The first stall catches a full pipeline.
        (-1, 0), (0, -2), (-128, 3), (7, -9), held, held, held, (0, 0),
        # 8..15. Accept a sample behind a blocked, valid zero.
        None, (127, -128), (-64, -33), (-64, -33), None, None, None, (13, -14),
        # 16..23. Reset cancels two samples. Reoffer the third afterwards.
        (-15, 16), (17, -18), (17, -18), (17, -18), None, None,
        (-b, 3), (b - 1, -b),
        # 24..31. Test the two independent sign bits and drain.
        (-b, -b), high, high, high, (0, -b), (1, 1 - b), None, None,
    ]
    for edge, pair in enumerate(offers):
        left, right = pair if pair is not None else (42, -7)
        word = ((right % (2 * b)) << width) | (left % (2 * b))
        ready = edge not in (4, 5, 9, 10, 17, 25, 26)
        yield word, pair is not None, ready, edge == 18


def rows(width):
    """Generate the complete pin trace using two independently enabled slots."""
    sign = bound(width)
    mask = 2 * sign - 1

    def magnitude(lane):
        return (-lane & mask) if lane & sign else lane

    front = back = None
    trace = []
    for data, valid, ready, reset in stimulus(width):
        def sample(clock):
            space = front is None or back is None or ready
            return dict(Clock=clock, Reset=str(int(reset)), InValid=str(int(valid)),
                        OutReady=str(int(ready)), Data=f"{data:0{2*width}b}",
                        InReady=str(int(space and not reset)),
                        OutValid=str(int(back is not None and not reset)),
                        Value=f"{(back or 0):0{2*width}b}")

        trace.append(sample("0"))
        if reset:
            front = back = None
        else:
            move = back is None or ready
            if move:
                back = front
            if move or front is None:
                low = magnitude(data & mask)
                high = magnitude(data >> width)
                front = (high << width) | low if valid else None
        trace.append(sample("1"))
    return trace


def check(width, rows):
    """Check arbitrary complete traces using only transactions and their age.

    The oldest pair becomes visible two edge intervals after acceptance,
    provided all older pairs have left. If blocked it stays at the head.
    Synchronous reset masks both handshakes immediately. The old output
    data remain observable until the reset edge clears the queue.
    """
    bound(width)
    if not rows or len(rows) % 2:
        raise ValueError("expected complete sample pairs")
    pending = deque()
    delivered = []
    held = None
    for index, pins in enumerate(rows):
        edge, post = divmod(index, 2)
        if set(pins) != set(PINS):
            raise ValueError(f"pin set at sample {index}")
        for pin, bits in pins.items():
            n = 2 * width if pin in ("Data", "Value") else 1
            if not isinstance(bits, str) or len(bits) != n or set(bits) - {"0", "1"}:
                raise ValueError(f"invalid {pin} at sample {index}")
        if pins["Clock"] != str(post):
            raise ValueError(f"clock phase at sample {index}")
        if post and any(pins[p] != rows[index - 1][p] for p in INPUTS[1:]):
            raise ValueError(f"inputs changed across edge {edge}")

        reset = pins["Reset"] == "1"
        ready = pins["OutReady"] == "1"
        offer = pins["Data"] if pins["InValid"] == "1" else None
        can_take = not reset and (len(pending) < 2 or ready)
        if (pins["InReady"] == "1") != can_take:
            raise ValueError(f"input readiness at sample {index}")
        visible = bool(pending) and pending[0][0] <= edge + post
        if (pins["OutValid"] == "1") != (visible and not reset):
            raise ValueError(f"output validity at sample {index}")
        actual = (int(pins["Value"][width:], 2), int(pins["Value"][:width], 2))
        expected = pending[0][1] if visible else (0, 0)
        if actual != expected:
            raise ValueError(f"output at sample {index}: {actual}, expected {expected}")
        if post:
            continue
        if reset:
            pending.clear()
            held = None
            continue
        if held is not None and offer != held:
            raise ValueError(f"source changed at edge {edge}")
        held = offer if not can_take else None
        if visible and ready:
            delivered.append((edge, *actual))
            pending.popleft()
        if offer is not None and can_take:
            # Decode signed bytes directly, independently of magnitude().
            raw = int(offer, 2).to_bytes(width // 4, "little")
            cut = width // 8
            pair = tuple(abs(int.from_bytes(part, "little", signed=True))
                         for part in (raw[:cut], raw[cut:]))
            pending.append((edge + 2, pair))

    if pending or held is not None:
        raise ValueError("incomplete drain")
    return delivered


if __name__ == "__main__":
    for w in (8, 16):
        trace = rows(w)
        print(f"Stereo{w}: {len(trace) // 2} edges (edge, left, right)")
        print(check(w, trace))
