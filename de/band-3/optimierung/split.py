"""One more active step between FIR rounding and saturation, same windows."""
from fir_vectors import FIRST, SECOND, CANCELED, PORTS, bits, deliveries, impulse, reference


# Full rate for eight jobs. Repeat with a shared hold, then cancel a pending job.
WINDOWS = dict(zip(range(0, 64, 8), SECOND, strict=True))
WINDOWS.update(zip((70, 79, 89, 97), FIRST, strict=True))
WINDOWS[110] = CANCELED
WINDOWS[122] = impulse(3, 64)
PAUSES = (74, 83, 84, 121)
RESET = 121
LATENCY = {"FirF": 11, "FirSplit": 12}


def vectors(name):
    """Keep inputs unchanged across all eight active steps of a job."""
    due = {}
    tick = available = value = 0
    valid = False
    rows = []
    for edge in range(136):
        offer = edge in WINDOWS
        if offer:
            samples, taps = WINDOWS[edge]
        advance, reset = edge not in PAUSES, edge == RESET
        pins = dict(Reset=str(int(reset)), Advance=str(int(advance)),
                    InValid=str(int(offer)))
        pins.update({f"X{i}": bits(x, 12) for i, x in enumerate(samples)})
        pins.update({f"H{i}": bits(h, 8) for i, h in enumerate(taps)})

        def sample(clock):
            ready = advance and not reset and tick >= available
            return dict(pins, Clock=clock, InReady=str(int(ready)),
                        OutValid=str(int(valid)), Value=bits(value, 12))

        low = sample("0")
        if reset:
            due.clear()
            tick = available = value = 0
            valid = False
        elif advance:
            if offer:
                if low["InReady"] != "1":
                    raise ValueError(f"{name}: overlapping windows at edge {edge}")
                due[tick + LATENCY[name]] = reference(samples, taps)
                available = tick + 8
            tick += 1
            valid = tick in due
            if valid:
                value = due.pop(tick)
        rows.extend((low, sample("1")))
    if due or valid:
        raise ValueError("incomplete drain")
    return rows


def compare(original, split):
    """Check all stimulus pins, held results, edge numbers and signed payloads."""
    if len(original) != len(split) or len(split) != 272:
        raise ValueError("missing samples")
    for i, (old, new) in enumerate(zip(original, split)):
        if any(old[key] != new[key] for key in (*PORTS, "InReady")):
            raise ValueError("different stimulus or acceptance", i)
    # Compare both sides of each physical edge, including the idle data
    # register. On an enabled edge the split filter inherits the old output
    # of the unmodified filter. A hold keeps the previous split output.
    previous = ("0", "0" * 12)
    for k in range(0, len(original), 2):
        before, after = split[k:k+2]
        if (before["OutValid"], before["Value"]) != previous:
            raise ValueError("unstable registered output", k // 2)
        if before["Reset"] == "1":
            previous = ("0", "0" * 12)
        elif before["Advance"] == "1":
            previous = (original[k]["OutValid"], original[k]["Value"])
        if (after["OutValid"], after["Value"]) != previous:
            raise ValueError("incorrect active delay", k // 2)
    expected = [2047, -2048, 1, -1, 0, 0, 273, -273, 1, 8, 1, 72, 4]
    for rows, edges in (
            (original, [11, 19, 27, 35, 43, 51, 59, 67, 82, 92, 100, 108, 133]),
            (split, [12, 20, 28, 36, 44, 52, 60, 68, 85, 93, 101, 109, 134])):
        if deliveries(rows) != list(zip(edges, expected, strict=True)):
            raise ValueError("incorrect delivery", deliveries(rows))
        for edge in PAUSES:
            low, high = rows[2*edge:2*edge+2]
            for key in ("OutValid", "Value"):
                held = low[key] if edge != RESET else "0" * len(low[key])
                if high[key] != held:
                    raise ValueError("incorrect freeze or reset", edge)
    # The original is about to deliver at reset. Its replacement still has
    # the job in the inserted register. Both have to discard it.
    if (original[2*RESET]["OutValid"], split[2*RESET]["OutValid"]) != ("1", "0"):
        raise ValueError("reset in wrong phase")


def cases():
    rows = {name: vectors(name) for name in LATENCY}
    compare(rows["FirF"], rows["FirSplit"])
    for name in LATENCY:
        yield name + ".cs", "Book.EX178." + name, PORTS, rows[name]


if __name__ == "__main__":
    for _, model, _, data in cases():
        print(model, len(data) // 2, "edges", deliveries(data))
