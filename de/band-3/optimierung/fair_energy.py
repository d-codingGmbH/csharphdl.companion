"""LP-03. Audit work before normalizing energy. No device power estimates.

An isolated frame starts from empty histories and no outstanding transactions.
Times are physical edge numbers. Filter stalls leave the front end running.
The timing model assumes queued snapshots and an unlimited input queue.
"""
from dataclasses import dataclass
from math import isfinite
from polyphase import reference
from signal_path import PLANS, fir


PERIOD = 800
STALLS = (737, 738, 739)
MODES = (("B", False), ("C", False), ("D", False), ("F", False), ("F", True))


def inputs():
    """(edge, channel, raw sample), with zero offset and unit gain."""
    for i in range(64):
        n, channel = divmod(i, 4)
        values = (64 if n == 0 else 0, 64, -64, 64 * (n + 1))
        yield 20 + 10*i + (80 if i >= 32 else 0), channel, values[channel]


@dataclass(frozen=True)
class Job:
    raw: int
    start: int
    present: int
    taken: int
    channel: int
    index: int
    value: int

    @property
    def useful(self):
        return self.index % 4 == 3

    @property
    def identity(self):
        return self.channel, self.index, self.value


def schedule(name, full=False, stalls=STALLS, *, alternate=False):
    """Run far enough to expose late or missing deliveries beyond PERIOD."""
    if alternate and (name != "F" or full):
        raise ValueError("use alternating extras only with early F")
    plan = PLANS[name]
    stops = set(stalls)
    if any(type(t) is not int or t < 0 for t in stops):
        raise ValueError("invalid stall")
    source = list(inputs())
    end = source[-1][0] + len(source)*plan.interval + plan.latency + len(stops) + 2
    enabled = [t for t in range(end) if t not in stops]
    histories = [[0] * 16 for _ in range(4)]
    counts = [0] * 4
    next_free = 0
    jobs = []
    for raw, channel, sample in source:
        n = counts[channel]
        counts[channel] += 1
        snapshot = histories[channel] = [sample] + histories[channel][:-1]
        if not full and n % 4 != 3 and not (alternate and channel % 2 == 0):
            continue
        while enabled[next_free] < raw + 1:
            next_free += 1
        finish = next_free + plan.latency
        jobs.append(Job(raw, enabled[next_free], enabled[finish - 1] + 1,
                        enabled[finish], channel, n, fir(snapshot, name)))
        next_free += plan.interval
    return jobs


def check(jobs, stop=PERIOD, stalls=STALLS):
    """Compare every useful transfer against direct convolution, then audit time."""
    target = [(c, n, y) for c, n, _, y in reference((c, x) for _, c, x in inputs())]
    actual = [job for job in jobs if job.useful and 0 <= job.taken < stop]
    if [job.identity for job in actual] != target:
        raise ValueError("incomplete or incorrect delivery")
    if stop != PERIOD or any(j.taken >= stop for j in jobs):
        raise ValueError("wrong frame or unfinished work")
    source = list(inputs())
    for j in actual:
        if j.raw != source[4*j.index + j.channel][0]:
            raise ValueError("input time")
        if not (j.raw < j.start < j.present <= j.taken):
            raise ValueError("invalid pipeline order")
    if any(j.taken - j.raw > 50 for j in actual):
        raise ValueError("deadline")
    stops = set(stalls)
    for j in jobs:
        if j.start in stops or j.taken in stops or any(
                t not in stops for t in range(j.present, j.taken)):
            raise ValueError("stall")
    if any(a.taken >= b.taken for a, b in zip(jobs, jobs[1:])):
        raise ValueError("delivery order")
    return len(actual)


def normalize(integral, idle, count):
    energies = (integral, idle)
    if count <= 0 or not all(isfinite(x) and x >= 0 for x in energies):
        raise ValueError("invalid count or integral")
    return integral / count, (integral - idle) / count


def summary(name, full=False):
    jobs = schedule(name, full)
    useful = [job for job in jobs if job.useful]
    return (len(jobs), len(jobs) * (8 if name == "F" else 16),
            useful[0].taken, useful[-1].taken,
            sum(j.taken - j.present + 1 for j in useful), check(jobs))


def main():
    print("plan, full, jobs, products, first, last, valid, transfers")
    for name, full in MODES:
        print(name, full, *summary(name, full))
    middle = schedule("F", alternate=True)
    print("F intermediate, jobs, products, transfers", len(middle), 8*len(middle), check(middle))
    print("channel 0 to 3, four useful results each")
    jobs = schedule("C")
    for channel in range(4):
        print(channel, [j.value for j in jobs if j.channel == channel])
    for stop in (740, 750):
        for name, full in MODES:
            print("transfers before", stop, name, full,
                  sum(j.useful and j.taken < stop for j in schedule(name, full)))


if __name__ == "__main__":
    main()
