"""Edge-level experiments for EX-157 to EX-162. Run with Python 3."""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Event:
    edge: int
    offered: tuple | None
    accepted: bool
    visible: tuple | None
    ready: bool


def simulate(kind, releases, blocked=(), *, drop_on_swap=False):
    """Old outputs are sampled before all registers advance together."""
    if kind not in ('bypass', 'register', 'global', 'elastic'):
        raise ValueError(kind)
    depth = 1 if kind in ('bypass', 'register') else 3
    slots = [None] * depth
    source = deque((t, (i, x)) for i, (t, x) in enumerate(releases))
    trace = []
    end = max([0, *blocked, *(t for t, _ in releases)]) + 2 * len(source) + depth + 2
    for edge in range(end):
        ready = edge not in blocked
        offer = source[0][1] if source and source[0][0] <= edge else None
        visible = slots[-1]
        if kind == 'bypass':
            accept = visible is None and offer is not None
            if visible is None:
                visible = offer
            slots[0] = None if ready else visible
        else:
            advance = [False] * depth
            advance[-1] = ready or visible is None
            for i in reversed(range(depth - 1)):
                advance[i] = advance[i + 1] or (kind == 'elastic' and slots[i] is None)
            accept = advance[0] and offer is not None
            for i in reversed(range(depth)):
                if not advance[i]:
                    continue
                value = slots[i - 1] if i else offer
                if i and value is not None:
                    tag, x = value
                    value = (tag, x - 120 if i == 1 else -4 <= x <= 4)
                slots[i] = value
            if drop_on_swap and accept and visible is not None and ready:
                slots[0] = None
        trace.append(Event(edge, offer, accept, visible, ready))
        if accept:
            source.popleft()
    return trace


def check(trace, releases, *, pipeline=False):
    """Observe pins only. Accept before pop permits a same-edge bypass."""
    expected, pending = deque(enumerate(x for _, x in releases)), deque()
    source_hold = sink_hold = None
    times = [[None] * 4 for _ in releases]
    for event in trace:
        t, request, accept, output, ready = (event.edge, event.offered, event.accepted,
                                              event.visible, event.ready)
        if source_hold is not None and request != source_hold:
            raise ValueError(('unstable input', t))
        if sink_hold is not None and output != sink_hold:
            raise ValueError(('unstable output', t))
        if request is not None:
            if not expected or request != expected[0] or t < releases[request[0]][0]:
                raise ValueError(('wrong request', t))
            row = times[request[0]]
            if row[0] is None:
                row[0] = t
        if accept:
            if request is None:
                raise ValueError(('empty input', t))
            i, x = expected.popleft()
            times[i][1] = t
            pending.append((i, 116 <= x <= 124 if pipeline else x))
        if output is not None:
            if not pending or pending[0] != output:
                raise ValueError(('order or value', t, output))
            row = times[output[0]]
            if row[2] is None:
                row[2] = t
            if ready:
                pending.popleft()
                row[3] = t
        source_hold = request if not accept else None
        sink_hold = output if not ready else None
    if pending or expected:
        raise ValueError('incomplete drain')
    return times


def interleave(items, latency=2):
    """One pipelined adder. A channel can use a result on its return edge."""
    if latency < 1:
        raise ValueError('positive latency required')
    available, sums, returned = {}, {}, []
    for edge, (channel, value) in enumerate(items):
        if edge < available.get(channel, 0):
            raise ValueError(('read before return', edge, channel))
        sums[channel] = sums.get(channel, 0) + value
        available[channel] = edge + latency
        returned.append((edge + latency, channel, sums[channel]))
    return returned


def pairs(values):
    """Two lanes read one pair, reducing to one feedback addition every two cycles."""
    total = 0
    for i in range(0, len(values), 2):
        left = values[i]
        right = values[i+1] if i+1 < len(values) else 0
        total += left + right
        yield total


def calibrate(x, select_large, speculative):
    candidates = (x + 3, x + 11)
    cycles = 3 if speculative and select_large else 2
    return candidates[select_large], 10 * cycles


def burst(words, group, deep, setup_ns=0):
    """Exact completion time in ns. No enforced gap between groups."""
    if not 0 < group <= words or setup_ns < 0:
        raise ValueError('invalid workload')
    latency, period = (5, 5) if deep else (2, 10)
    return sum(setup_ns + (latency + min(group, words - start) - 1) * period
               for start in range(0, words, group))


def run():
    data = list(enumerate((0x12, 0x34, 0x56)))
    for kind in ('bypass', 'register'):
        for blocked in ((), (1, 2)):
            rows = check(simulate(kind, data, blocked), data)
            print('EX-157', kind, blocked, rows, 'ns', [10*(t-a) for _, a, _, t in rows])
    choices = [False]*8 + [True]*2
    for speculative in (False, True):
        pixels, times = zip(*(calibrate(242, c, speculative) for c in choices))
        print('EX-158', pixels, 'mean ns', sum(times)/len(times), 'late', sum(t>25 for t in times))
    for case, blocked in (([0, 1, 2, 3], (3,)), ([0, 1, 3, 4], (3, 4, 5))):
        data = list(zip(case, (120, 125, 119, 116)))
        for kind in ('global', 'elastic'):
            rows = check(simulate(kind, data, blocked), data, pipeline=True)
            window = rows[-1][-1] - rows[0][1]
            print('EX-159', kind, blocked, rows, Fraction(len(rows)*120, window), 'MS/s')
    print('EX-160', interleave(zip('UVWUVW', (3, 5, 7, 4, 6, 8))))
    print('EX-160 unrolled', list(pairs([3, 4, 9, 2])))
    a, b, c, overhead = 3100, 2900, 1300, 800
    print('EX-161 periods in ps', [overhead + max(pair)
          for pair in ((a+b, c), (a, b+c), (a, b, c))])
    for n in (1, 2, 8, 64):
        for size in sorted({min(n, 2), min(n, 5), n}):
            print('EX-162 words, group, K, T, T+setup [ns]', n, size,
                  burst(n, size, False), burst(n, size, True), burst(n, size, True, 15))


if __name__ == '__main__':
    run()
