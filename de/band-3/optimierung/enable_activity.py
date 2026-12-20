"""EX-174. Steady state at the input and registered output of EX-157.

The sink is always ready. The useful flag is an external workload label.
Neither it nor the stimulus generator belongs to the nine counted Q pins.
"""
from typing import NamedTuple

PERIOD = 64
PROFILES = {"idle": 0, "burst": 16, "busy": 64}
MODES = ("free", "ce", "isolated")


class Edge(NamedTuple):
    phase: int
    useful: bool     # intended workload at the input
    valid: bool      # InValid before the edge
    data: int        # Data before the edge
    full: bool       # OutValid before the edge
    saved: int       # Value before the edge
    marked: bool     # delayed usefulness flag at the output
    full_q: bool     # Full after the edge
    saved_q: int     # Saved after the edge


class Activity(NamedTuple):
    transfers: int
    useful: int
    data: int
    valid: int
    saved: int
    full: int

    @property
    def q(self):
        return self.saved + self.full


def drive(phase, length, mode):
    useful = phase < length
    valid = useful or (length > 0 and mode == "free")
    pattern = 0x55 if phase % 2 else 0xAA
    data = pattern if length and (useful or mode != "isolated") else 0
    return useful, valid, data


def trace(profile, mode, warmup=1, fault=None):
    """Start empty after reset. Return exactly one period after warm-up."""
    if profile not in PROFILES or mode not in MODES:
        raise ValueError("profile or mode")
    if type(warmup) is not int or warmup < 0 or fault not in (None, "mask", "clear"):
        raise ValueError("warm-up or fault")
    full, saved, marked = False, 0, False
    rows = []
    for t in range((warmup + 1) * PERIOD):
        phase = t % PERIOD
        useful, valid, data = drive(phase, PROFILES[profile], mode)
        # With OutReady=1 the old byte leaves if valid. A replacement wins.
        next_saved = data if valid else (0 if fault == "clear" else saved)
        flag = useful if fault == "mask" else marked
        if t >= warmup * PERIOD:
            rows.append(Edge(phase, useful, valid, data, full, saved, flag, valid, next_saved))
        full, saved, marked = valid, next_saved, useful
    return rows


def payload(rows):
    return [(e.phase, e.saved) for e in rows if e.full and e.marked]


def verify(rows, profile, mode):
    """Compare port values and workload phases with an independent periodic oracle."""
    length = PROFILES[profile]
    if mode not in MODES or len(rows) != PERIOD:
        raise ValueError("expected one period")
    count = PERIOD if mode == "free" and length else length
    driven = length if mode == "isolated" else (PERIOD if length else 0)
    pattern = (170, 85) * 32
    # In a steady burst the last accepted 55 is held to the next period.
    values = pattern[:count] + ((85 if count else 0),) * (PERIOD - count)
    for k, e in enumerate(rows):
        prev = (k - 1) % PERIOD
        if e.phase != k or e.useful != (k < length) or e.valid != (k < count):
            raise ValueError("input validity", k)
        if e.data != (pattern[k] if k < driven else 0):
            raise ValueError("data", k)
        if e.marked != (prev < length):
            raise ValueError("useful phase", k)
        if (e.full, e.saved) != (prev < count, values[prev]):
            raise ValueError("old register", k)
        if (e.full_q, e.saved_q) != (k < count, values[k]):
            raise ValueError("new register", k)
    wanted = sorted(((i + 1) % PERIOD, pattern[i]) for i in range(length))
    if payload(rows) != wanted:
        raise ValueError("useful transfers")


def count(rows, lanes=1):
    """Count steady-state activity per lane port, then scale identical lanes."""
    if type(lanes) is not int or lanes <= 0 or len(rows) != PERIOD:
        raise ValueError("lane count or trace length")
    data = sum((e.data ^ rows[k-1].data).bit_count()
               for k, e in enumerate(rows))
    saved = sum((e.saved ^ e.saved_q).bit_count() for e in rows)
    full = sum(e.full != e.full_q for e in rows)
    valid = sum(e.valid != rows[k-1].valid for k, e in enumerate(rows))
    transfers = sum(e.full for e in rows)
    return Activity(*(lanes*n for n in (transfers, len(payload(rows)), data, valid, saved, full)))


def measure(profile, mode, lanes=1):
    rows = trace(profile, mode)
    verify(rows, profile, mode)
    return count(rows, lanes)


def main():
    for profile in PROFILES:
        for mode in MODES:
            one = measure(profile, mode)
            bank = measure(profile, mode, 256)
            print(profile, mode, one, "Q", one.q, "Q x 256", bank.q,
                  "useful x 256", bank.useful)
    for mode, fault in [("free", "mask"), ("isolated", "clear")]:
        rows = trace("burst", mode, fault=fault)
        try:
            verify(rows, "burst", mode)
        except ValueError as err:
            print("detected", fault, err, "useful", len(payload(rows)), "Q", count(rows).q)
        else:
            raise AssertionError("fault escaped")


if __name__ == "__main__":
    main()
