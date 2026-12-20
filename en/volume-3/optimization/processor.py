"""EX-203 to EX-206. Integer, instruction-count and cache models for Python 3.10+."""
from dataclasses import dataclass


def _loop(a, limit):
    """Shift and add. A missing limit selects the loop controlled by the multiplier."""
    term, remaining = a, a
    result = rounds = 0
    instructions = 2 if limit is None else 3
    while True:
        instructions += 2  # test the low bit, branch over the addition
        if remaining & 1:
            result += term
            instructions += 1
        term <<= 1
        remaining >>= 1
        rounds += 1
        instructions += 3  # two shifts and the loop branch
        if limit is not None:
            instructions += 1  # decrement the separate loop counter
        if (remaining == 0 if limit is None else rounds == limit):
            break
    instructions += 1  # add the square to the running sum
    return result, 3 * instructions


def square(a, early=False):
    """Return one square and LP-02-C cycles including the accumulation instruction."""
    if type(a) is not int or not 0 <= a <= 2048:
        raise ValueError("expected the magnitude of a signed 12-bit sample")
    return _loop(a, None if early else 12)


def block(magnitudes):
    """Return the exact sum and three cycle counts. Input loads are outside the window."""
    total = fixed = early = mul = 0
    for a in magnitudes:
        value, cycles = square(a)
        other, shorter = square(a, early=True)
        if value != a * a or other != value:
            raise ValueError(f"incorrect square for {a}")
        total += value
        fixed += cycles
        early += shorter
        mul += 5 + 3
    return total, fixed, early, mul


@dataclass(frozen=True)
class CacheRun:
    trace: str  # one H (hit) or M (miss) per word read

    @property
    def hits(self):
        return self.trace.count("H")

    @property
    def fills(self):
        return self.trace.count("M")

    @property
    def bus_bytes(self):
        return 16 * self.fills

    @property
    def cycles(self):
        return len(self.trace) + 6 * self.fills


def cache(base, grouped=False):
    """Read two disjoint arrays from a cold direct-mapped cache. Addresses are bytes."""
    if type(base) is not int or not 64 <= base <= 2**32 - 64 or base % 4:
        raise ValueError("expected a disjoint, word-aligned B array in 32-bit memory")
    tags = [None] * 4
    trace = []
    step = 4 if grouped else 1
    for start in range(0, 16, step):
        for origin in (0, base):
            for i in range(start, start + step):
                address = origin + 4 * i
                slot = (address >> 4) & 3
                tag = address >> 6
                trace.append("H" if tags[slot] == tag else "M")
                tags[slot] = tag
    return CacheRun("".join(trace))


def read_pair(check_tag=True):
    """Read addresses 0 and 68 with RAM values equal to their byte addresses."""
    slots = [None] * 4
    words = []
    for address in (0, 68):
        line, offset = divmod(address, 16)
        slot = line % 4
        if slots[slot] is None or (check_tag and slots[slot] != line):
            slots[slot] = line
        words.append(16 * slots[slot] + offset)
    return tuple(words)


def prefetch(cycles_per_word, overlap=True, lines=8, fill=6):
    """Finish edge for whole four-word lines with or without a one-line lookahead."""
    if any(type(n) is not int or n < 0 for n in (cycles_per_word, lines, fill)):
        raise ValueError("counts must be nonnegative integers")
    if not lines:
        return 0
    work = 4 * cycles_per_word
    interval = max(work, fill) if overlap else work + fill
    return fill + (lines - 1) * interval + work


def verify():
    """Check all magnitudes, fixed examples, timing formulas and counterexamples."""
    for a in range(2049):
        r = max(1, a.bit_length())
        w = a.bit_count()
        if square(a) != (a*a, 3 * (76 + w)):
            raise ValueError(f"fixed loop at {a}")
        if square(a, True) != (a*a, 3 * (3 + 5*r + w)):
            raise ValueError(f"early exit at {a}")

    values = [2048, 0, 3, 7] * 16
    if block(values) != (67_109_792, 14_880, 5_184, 512):
        raise ValueError("block cost")
    # Negative control: eleven iterations miss the one hot bit of magnitude 2048.
    if sum(_loop(a, 11)[0] for a in values) != 928:
        raise ValueError("counterexample for omitted high bit")
    for base, first, cycles in [(64, "MMMMMMMM", 224), (68, "MMMMMMMM", 224),
                                (72, "MMMMMMHH", 176), (76, "MMMMHHHH", 128),
                                (80, "MMHHHHHH", 80)]:
        run = cache(base)
        if run.trace != first * 4 or run.cycles != cycles:
            raise ValueError(f"alternating reads at {base}")
    if read_pair() != (0, 68) or read_pair(False) != (0, 4):
        raise ValueError("counterexample for omitted tag check")
    grouped = cache(64, grouped=True)
    if grouped.trace != "MHHH" * 8 or grouped.cycles != 80 or grouped.bus_bytes != 128:
        raise ValueError("grouped reads")
    if (prefetch(2, False), prefetch(2), prefetch(1), prefetch(2, fill=9)) != (112, 70, 52, 80):
        raise ValueError("prefetch schedule")


if __name__ == "__main__":
    verify()
    print("Q, fixed, early, MUL", block([2048, 0, 3, 7] * 16))
    print("B, grouped, hits, fills, bus bytes, cycles, first eight accesses")
    for base, grouped in [(64, False), (68, False), (72, False),
                          (76, False), (80, False), (64, True)]:
        run = cache(base, grouped)
        print(base, grouped, run.hits, run.fills, run.bus_bytes, run.cycles, run.trace[:8])
    print("Sequential, prefetch (2 cycles/word), prefetch (1 cycle/word)",
          prefetch(2, False), prefetch(2), prefetch(1))
