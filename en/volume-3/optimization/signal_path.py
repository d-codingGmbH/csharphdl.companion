"""LP-03 integer reference and A-H scheduling experiment. Python 3.10+."""
from dataclasses import dataclass
from itertools import chain


@dataclass(frozen=True)
class Plan:
    multipliers: int
    interval: int
    latency: int

    def admissible(self):
        return self.multipliers <= 2 and self.interval <= 10 and self.latency + 1 <= 50


PLANS = dict(A=Plan(16, 1, 3), B=Plan(16, 1, 3), C=Plan(16, 1, 6), D=Plan(1, 16, 18),
             E=Plan(4, 4, 8), F=Plan(1, 8, 11), G=Plan(1, 8, 11), H=Plan(1, 8, 11))
TAPS = tuple(range(1, 9)) + tuple(range(8, 0, -1))


def clip(x):
    return min(2047, max(-2048, x))


def tree(values):
    while len(values) > 1:
        values = [a+b for a, b in zip(values[::2], values[1::2], strict=True)]
    return values[0]


def fir(history, variant, taps=TAPS):
    if len(history) != 16 or len(taps) != 16 or not all(-128 <= h <= 127 for h in taps):
        raise ValueError('16 signed 8-bit taps required')
    if not all(-2048 <= x <= 2047 for x in history):
        raise ValueError('history outside signed 12-bit range')
    if variant in ('F', 'G', 'H'):
        if taps != taps[::-1] or (variant == 'G' and taps != TAPS):
            raise ValueError('coefficient contract')
        products = [(history[i]+history[15-i])*taps[i] for i in range(8)]
    else:
        products = [x*h for x, h in zip(history, taps)]
    plan = PLANS[variant]
    if variant in ('B', 'C'):
        total = tree(products)
    elif variant == 'E':
        total = tree([sum(products[lane::plan.multipliers]) for lane in range(4)])
    else:
        total = 0
        for product in products:
            total += product
            limit = 1 << (18 if variant == 'G' else 23)
            if not -limit <= total < limit:
                raise OverflowError('accumulator')
    rounded = (abs(total)+32) >> 6
    return clip(-rounded if total < 0 else rounded)


def stream(samples, variant, *, taps=TAPS, offsets=(0,)*4, gains=(1,)*4, pauses=()):
    """Samples are fixed in channel order. Pauses freeze all stages and the sink.

    The source holds any request whose nominal release is in the past.
    A schedule covers arithmetic capacity only. History is snapshotted on entry.
    """
    if len(offsets) != 4 or len(gains) != 4 or any(g not in (1, 2, 4) for g in gains):
        raise ValueError('invalid channel configuration')
    if any(not -2048 <= x <= 2047 for x in chain(samples, offsets)):
        raise ValueError('signed 12-bit data required')
    plan = PLANS[variant]
    histories = [[0]*16 for _ in range(4)]
    slots = [0]*4
    stats = [[] for _ in range(4)]
    blocks, outputs, timeline = [], [], []
    edge = 0
    while len(timeline) <= len(samples)*max(10, plan.interval) + plan.latency + 1:
        if edge not in pauses:
            timeline.append(edge)
        edge += 1
    start = 0
    for i, raw in enumerate(samples):
        while timeline[start] < 10*i:
            start += 1
        ch = i % 4
        x = clip((raw - offsets[ch])*gains[ch])
        history = histories[ch]
        history.insert(0, x)
        history.pop()
        y = fir(history, variant, taps)
        finish = timeline[start + 1 + plan.latency]
        outputs.append((ch, y, timeline[start], finish))
        start += plan.interval
        slots[ch] = (slots[ch]+1) % 4
        if not slots[ch]:
            batch = stats[ch]
            batch.append(y)
            if len(batch) == 64:
                blocks.append((ch, min(batch), max(batch), sum(batch), sum(z*z for z in batch)))
                batch.clear()
    return outputs, blocks


def divide(n, d, unroll=1):
    if not 0 <= n < 64 or not 1 <= d < 64 or unroll not in (1, 2):
        raise ValueError('unsigned six-bit operands and nonzero divisor required')
    r = q = 0
    for i in reversed(range(6)):
        r = 2*r + ((n >> i) & 1)
        q *= 2
        if r >= d:
            r -= d
            q += 1
        if i % unroll == 0:
            yield q, r


def windows(pauses):
    rows = [[0]*5 for _ in range(2)]
    pixels = 0
    edge = 0
    columns = []
    while pixels < 20:
        if edge not in pauses:
            y, x = divmod(pixels, 5)
            pixels += 1
            old, recent = rows
            if x == 0:
                columns.clear()
            columns.append((old[x], recent[x], pixels))
            old[x], recent[x] = recent[x], pixels
            if x >= 2 and y >= 2:
                yield edge, sum(map(sum, columns[-3:]))
        edge += 1


def fft4(x):
    a, b, c, d = x
    e, f, u, v = a+c, a-c, b+d, b-d
    return (e+u, f-1j*v, e-u, f+1j*v)


def running(samples):
    old = [0]*4
    total = 0
    for i, x in enumerate(samples):
        total += x - old[i%4]
        old[i%4] = x
        yield total


def histogram(pixels, forward=True):
    counts, pending = {}, None
    for x in pixels:
        base = counts.get(x, 0)
        if pending is not None:
            tag, updated = pending
            counts[tag] = updated
            if tag == x and forward:
                base = updated
        pending = (x, base+1)
    if pending is not None:
        counts[pending[0]] = pending[1]
    return counts


def matrix():
    a, b = [[1, 2], [3, 4]], [[5, 6], [7, 8]]
    out = [[0, 0], [0, 0]]
    for t in range(4):
        for i in range(2):
            for j in range(2):
                k = t-i-j
                if k in (0, 1):
                    out[i][j] += a[i][k] * b[k][j]
    return out


def multiplier_input(variant, slot, pins):
    """Eight useful pairs followed by two idle intervals in F and H."""
    if variant not in ('F', 'H') or not 0 <= slot < 10:
        raise ValueError('only the single-lane symmetric schedule')
    return pins if slot < 8 or variant == 'F' else (0, 0)


def run():
    print('EX-177', list(running([8, 4, 0, 0, 4])))
    data = [64, 0, 0, 0]*512
    for name, plan in PLANS.items():
        outputs, blocks = stream(data, name)
        print(name, plan, 'time budget and slots', plan.admissible(), 'last edge', outputs[-1][-1],
              'channel 0', blocks[::4])
    print('EX-179', list(divide(53, 5, 2)))
    print('EX-181', list(windows({12, 13, 17})))
    print('EX-182', histogram([7, 7, 9, 7]))
    print('EX-183', matrix())
    print('EX-184', fft4((1, 2, 3, 4)), fft4((0, -2048, 0, 0)))


if __name__ == '__main__':
    run()
