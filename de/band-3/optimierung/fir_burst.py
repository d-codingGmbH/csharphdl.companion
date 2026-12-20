"""LP-03. Four retained windows in 31 cycles, then a long gap.

Zero is the edge accepting the first raw sample in the burst. Correction
takes one cycle. The producer keeps updating while the MAC can be stopped.
"""
from dataclasses import dataclass
from signal_path import PLANS, TAPS


@dataclass(frozen=True)
class Job:
    channel: int
    ready: int
    start: int
    last: int
    handoff: int

    @property
    def delay(self):
        return self.handoff - (self.ready - 1)

    @property
    def safe(self):
        # The next window is already on the input pins at ready+40.
        return self.last < self.ready + 40


def schedule(name, pauses=(), bursts=2):
    if name not in ("D", "F") or bursts < 1:
        raise ValueError("use D or F and at least one burst")
    interval, latency = PLANS[name].interval, PLANS[name].latency
    stop = set(pauses)
    if any(type(t) is not int or t < 1 for t in stop):
        raise ValueError("positive edge numbers required")
    ready = [160*b + 10*c + 1 for b in range(bursts) for c in range(4)]
    # An index into this list is an advancing edge of the filter alone.
    edges = [t for t in range(1, ready[-1]+len(stop)+len(ready)*interval+latency+2)
             if t not in stop]
    cursor = 0
    jobs = []
    for i, t in enumerate(ready):
        while edges[cursor] < t:
            cursor += 1
        jobs.append(Job(i % 4, t, edges[cursor], edges[cursor+interval-1],
                        edges[cursor+latency]))
        cursor += interval
    # In-service storage is separate. A simultaneous dequeue makes room.
    depth = max(sum(j.ready <= t < j.start for j in jobs) for t in ready)
    return jobs, depth


def evaluate(job, values, n, *, snapshot):
    """Feed all sixteen taps at successive live or saved window positions."""
    if job.last - job.start != 15:
        raise ValueError("uninterrupted D jobs only")
    acc = 0
    for i, h in enumerate(TAPS):
        moved = (job.start + i - job.ready) // 40
        k = n - i + (0 if snapshot else moved)
        if k >= 0:
            acc += h * values[k]
    y = (abs(acc) + 32) // 64
    return acc, min(2047, max(-2048, -y if acc < 0 else y))


if __name__ == "__main__":
    for name in ("D", "F"):
        for lost in (0, 6, 7, 13, 14, 32, 33):
            batch, depth = schedule(name, range(1, lost+1))
            print(name, lost, "depth", depth, "delay", [j.delay for j in batch[:4]],
                  "stable", all(j.safe for j in batch))
    j = schedule("D", range(1, 8))[0][3]
    for snapshot in (True, False):
        print(j, "saved", snapshot, evaluate(j, [0, 1024] + [0]*15, 15, snapshot=snapshot))
