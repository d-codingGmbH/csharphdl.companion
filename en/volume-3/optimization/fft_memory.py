"""EX-218. Edge schedule and two physical banks for the 64-point transform.

A read at t makes a word available at t+1. A write at t may be read at t+1.
Each bank offers an independent read port and write port. No external stalls.
"""
from collections import Counter
from dataclasses import dataclass

from fft64 import butterfly, twiddle, reverse6


@dataclass(frozen=True)
class Path:
    multipliers: int
    interval: int
    latency: int


SHARED = Path(1, 4, 8)
PIPE = Path(4, 1, 5)
# EX-220 adds a read cycle to the registered cell's one to four cycles.
PARTITIONS = tuple(Path(4, 1, delay + 1) for delay in range(1, 5))


def address(i):
    if type(i) is not int or not 0 <= i < 64:
        raise ValueError("expected six address bits")
    return i.bit_count() & 1, i >> 1


def pairs(stage):
    if not 0 <= stage < 6:
        raise ValueError("stage")
    step = 1 << stage
    for i in range(64):
        if not i & step:
            yield i, i+step, (i % step)*(32//step)


def execute(samples, path, *, single_port=False, lsb_bank=False, omit_last=False):
    if path not in (SHARED, *PARTITIONS) or len(samples) != 64:
        raise ValueError("path or length")
    ram = [[None]*32 for _ in range(2)]
    reads, writes = {}, {}
    multiplier = Counter()
    both = 0

    def physical(i):
        return (i & 1, i >> 1) if lsb_bank else address(i)

    def port(t, i, reading):
        loc = bank, row = physical(i)
        active, other = (reads, writes) if reading else (writes, reads)
        if (t, bank) in active:
            raise ValueError(f"two accesses to the same port at {t}")
        if (t, bank) in other and (single_port or other[t, bank] == row):
            raise ValueError(f"port conflict at {t}")
        active[t, bank] = row
        return loc

    for t, sample in enumerate(samples):
        bank, row = port(t, reverse6(t), False)
        ram[bank][row] = (0, sample)
    start, bounds = 64, []
    for stage in range(6):
        events = {}
        for j, (a, b, k) in enumerate(pairs(stage)):
            issue = start + j*path.interval
            events[issue] = (a, b, k)
            for slot in range(4):
                multiplier[issue + 1 + slot//path.multipliers] += 1
        last = max(events) + path.latency
        pending = {}
        for t in range(start, last+1):
            if t in events and t in pending:
                both += 1
            if t in events:
                a, b, k = events[t]
                values = []
                for i in (a, b):
                    bank, row = port(t, i, True)
                    version, word = ram[bank][row]
                    if version != stage:
                        raise ValueError("stale operand")
                    values.append(word)
                u, v = butterfly(*values, twiddle(k))
                pending[t + path.latency] = ((a, u), (b, v))
            if t in pending and not (omit_last and t == last):
                for i, word in pending.pop(t):
                    bank, row = port(t, i, False)
                    ram[bank][row] = (stage + 1, word)
        if pending or any(version != stage+1 for bank in ram for version, _ in bank):
            raise ValueError("incomplete stage")
        bounds.append((start, max(events), last))
        start = last + 1
    outputs = []
    for i in range(64):
        bank, row = port(start+i, i, True)
        outputs.append(ram[bank][row][1])
    if max(multiplier.values()) > path.multipliers:
        raise ValueError("multiplier conflict")
    return outputs, dict(stages=bounds, simultaneous=both, first=start+1, last=start+64,
                         readWords=len(reads), writeWords=len(writes),
                         products=sum(multiplier.values()))


if __name__ == "__main__":
    from fft64 import fft64, tone
    data = tone(5)
    for policy in (SHARED, PIPE):
        output, counters = execute(data, policy)
        if output != fft64(data):
            raise ValueError("memory implementation differs from reference")
        print(policy, counters)
