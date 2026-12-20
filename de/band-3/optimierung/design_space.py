"""EX-213 and EX-214. An integer design-space model for the LP-03 FIR.

Cost is a teaching score. Delay counts cycles through delivery of the last of
64 corrected samples. The producer queues unaccepted requests in order.
"""
from itertools import product
from typing import NamedTuple


TAPS = tuple(range(1, 9)) + tuple(range(8, 0, -1))
LANES = (1, 2, 4, 8)
PORTS = (1, 2, 4, 8, 16)


class Design(NamedTuple):
    form: str
    lanes: int
    ports: int

    @property
    def name(self):
        return f"{self.form}{self.lanes}R{self.ports}"


class Plan(NamedTuple):
    design: Design
    interval: int
    latency: int
    cost: int


class Event(NamedTuple):
    channel: int
    index: int
    release: int
    start: int
    finish: int
    total: int
    word: int


def space():
    return [Design(*params) for params in product(("D", "P"), LANES, PORTS)]


def rejection(design, taps=TAPS):
    form, lanes, ports = design
    if form not in ("D", "P") or type(lanes) is not int or lanes not in LANES:
        return "architecture"
    if type(ports) is not int or ports not in PORTS:
        return "ports"
    if len(taps) != 16 or any(type(h) is not int or not -128 <= h <= 127 for h in taps):
        return "coefficients"
    if form == "P" and taps != taps[::-1]:
        return "symmetry"
    required = lanes if form == "D" else 2 * lanes
    if ports < required:
        return "read bandwidth"
    return None


def plan(design, taps=TAPS):
    problem = rejection(design, taps)
    if problem:
        raise ValueError(problem)
    form, m, p = design
    pair = int(form == "P")
    terms = 8 if pair else 16
    interval = terms // m
    levels = m.bit_length() - 1
    latency = interval + 2 + levels + pair
    cost = 8*m + 2*p + 2*(m-1) + pair*m
    return Plan(design, interval, latency, cost)


def workload():
    """Four channels, sixteen samples per channel, already offset/gain corrected."""
    values = []
    for n in range(16):
        ramp = (32 + 64*n) * (1 if n % 2 else -1)
        values.extend((64 if n == 0 else 0, 2047, -2048, ramp))
    return tuple(values)


def reference(values, taps=TAPS):
    """No windows or grouping. Walk the interleaved original samples by age."""
    rows = []
    for k in range(len(values)):
        total = sum(h * values[k-4*i] for i, h in enumerate(taps) if k >= 4*i)
        magnitude = (abs(total) + 32) // 64
        signed = -magnitude if total < 0 else magnitude
        rows.append((k % 4, k // 4, total, max(-2048, min(2047, signed))))
    return rows


def compute(window, taps, job):
    """Each step dispatches one product to every lane, then a tree reduces the lanes."""
    form, m, _ = job.design
    sums = [0] * m
    for step in range(job.interval):
        for lane in range(m):
            i = step*m + lane
            x = window[i]
            if form == "P":
                x += window[15-i]
            sums[lane] += x*taps[i]
            if not -(1 << 23) <= sums[lane] < (1 << 23):
                raise OverflowError("lane accumulator")
    while len(sums) > 1:
        sums = [sums[j] + sums[j+1] for j in range(0, len(sums), 2)]
    total = sums[0]
    if not -(1 << 23) <= total < (1 << 23):
        raise OverflowError("final accumulator")
    rounded = (total + (31 if total < 0 else 32)) >> 6
    return total, max(-2048, min(2047, rounded))


def check(rows, expected, job, spacing):
    if not rows or len(rows) != len(expected):
        raise ValueError("missing or surplus output")
    for k, (event, wanted) in enumerate(zip(rows, expected, strict=True)):
        if (event.channel, event.index, event.total, event.word) != wanted:
            raise ValueError("wrong identity, sum or output", k)
        earliest = 0 if k == 0 else rows[k-1].start + job.interval
        if event.release != k*spacing or event.start != max(event.release, earliest):
            raise ValueError("admission", k)
        if event.finish != event.start + job.latency:
            raise ValueError("delivery", k)


def trial(design, taps=TAPS, values=None, spacing=10):
    """Return a checked plan and ordered events. Inputs are in channel order 0..3."""
    job = plan(design, taps)
    values = workload() if values is None else tuple(values)
    if not values or any(type(x) is not int or not -2048 <= x <= 2047 for x in values):
        raise ValueError("signed 12-bit samples required")
    if type(spacing) is not int or spacing < 1:
        raise ValueError("positive release spacing required")
    history = [[0]*16 for _ in range(4)]
    rows = []
    free = 0
    for k, sample in enumerate(values):
        channel = k % 4
        release = k*spacing
        start = max(release, free)
        free = start + job.interval
        history[channel] = [sample] + history[channel][:15]
        total, word = compute(history[channel], taps, job)
        rows.append(Event(channel, k//4, release, start,
                          start + job.latency, total, word))
    check(rows, reference(values, taps), job, spacing)
    return job, rows


def candidates() -> list[tuple[str, int, int]]:
    result = []
    for design in space():
        if rejection(design) is None:
            job, rows = trial(design)
            result.append((design.name, job.cost, rows[-1].finish))
    return result


def main():
    print("ID       m   p   II    L    cost    cycles")
    for name, cost, delay in candidates():
        d = next(d for d in space() if d.name == name)
        job = plan(d)
        print(f"{name:6} {d.lanes:3} {d.ports:3} {job.interval:4} {job.latency:4}"
              f" {cost:7} {delay:9}")
    for d in space():
        reason = rejection(d)
        if reason:
            print("skip", d.name, reason)


if __name__ == "__main__":
    main()
