"""EX-178. Full-window tests for three signed, unscaled FIR datapaths.

Each input describes an already calibrated window, newest sample first.
Advance freezes the complete path when low. A reset overrides the freeze.
"""
PORTS = ('Clock', 'Reset', 'Advance', 'InValid',
         *(f'X{i}' for i in range(16)), *(f'H{i}' for i in range(16)))
# Initiation interval and latency in active edge intervals.
PLANS = {'FirA': (1, 3), 'FirD': (16, 18), 'FirF': (8, 11)}


def mirror(half):
    return half + half[::-1]


TAPS = mirror(tuple(range(1, 9)))
MIXED = mirror((-128, 127, -64, 63, -7, 4, 0, 1))
WINDOW = (123, -1, 1000, 11, -2000, 511, -9, 73,
          4, 2000, 0, -12, 7, -1008, 1, -120)


def impulse(index, value):
    return tuple(value if i == index else 0 for i in range(16)), TAPS


FIRST = (impulse(0, 64), impulse(7, 64), impulse(15, 64), ((64,) * 16, TAPS))
CANCELED = impulse(3, -1024)
SECOND = (
    ((-2048,) * 16, (-128,) * 16),  # exact accumulator value +2**22
    ((2047,) * 16, (-128,) * 16),
    impulse(0, 32), impulse(0, -32), impulse(0, 31), impulse(0, -31),
    (WINDOW, MIXED), (tuple(-x for x in WINDOW), MIXED),
)


def bits(value, width):
    if not -(1 << (width - 1)) <= value < (1 << (width - 1)):
        raise ValueError('signed input out of range', value, width)
    return format(value % (1 << width), f'0{width}b')


def reference(samples, taps):
    """Direct dot product with arbitrary precision and half ties away from zero."""
    if len(samples) != 16 or len(taps) != 16 or taps != taps[::-1]:
        raise ValueError('expected a 16-sample window with symmetric taps')
    total = sum(x * h for x, h in zip(samples, taps))
    magnitude, remainder = divmod(abs(total), 64)
    rounded = magnitude + int(remainder >= 32)
    return max(-2048, min(2047, -rounded if total < 0 else rounded))


def vectors(name):
    """Use a calendar of active edges, independent of the arithmetic structure."""
    interval, latency = PLANS[name]
    rows = []
    due = {}
    tick = available = 0
    valid = False
    value = 0

    def edge(window, offer, advance=True, reset=False):
        nonlocal tick, available, valid, value
        samples, taps = window
        inputs = dict(Reset=str(int(reset)), Advance=str(int(advance)),
                      InValid=str(int(offer)))
        inputs.update({f'X{i}': bits(x, 12) for i, x in enumerate(samples)})
        inputs.update({f'H{i}': bits(h, 8) for i, h in enumerate(taps)})

        def sample(clock):
            ready = advance and not reset and tick >= available
            return dict(inputs, Clock=clock, InReady=str(int(ready)),
                        OutValid=str(int(valid)), Value=bits(value, 12))

        low = sample('0')
        if reset:
            due.clear()
            tick = available = value = 0
            valid = False
        elif advance:
            if offer:
                if low['InReady'] != '1':
                    raise ValueError('overlapping input windows')
                due[tick + latency] = reference(samples, taps)
                available = tick + interval
            tick += 1
            valid = tick in due
            if valid:
                value = due.pop(tick)
        rows.extend((low, sample('1')))

    def stream(windows, starts, pause_at, pauses):
        # The source changes X and H only when presenting a new job.
        schedule = dict(zip(starts, windows, strict=True))
        window = windows[0]
        for active in range(starts[-1] + latency + 2):
            offer = active in schedule
            if offer:
                window = schedule[active]
            if active == pause_at:
                for _ in range(pauses):
                    edge(window, offer, advance=False)
            edge(window, offer)
        if due or valid:
            raise ValueError('stream did not drain')

    stream(FIRST, [i * interval for i in range(4)], latency, 2)
    edge(CANCELED, True)
    edge(CANCELED, False)
    edge(CANCELED, False, advance=False, reset=True)
    # A single active bubble before the fifth window tests idle phase zero.
    stream(SECOND, [i * interval + int(i >= 4) for i in range(8)], 1, 1)
    return rows


def deliveries(rows):
    """Count only enabled pre-edge offers, sign-extending the twelve output bits."""
    return [(t, int(row['Value'], 2) - 4096 * int(row['Value'][0]))
            for t, row in enumerate(rows[::2])
            if row['Advance'] == row['OutValid'] == '1' and row['Reset'] == '0']


def cases():
    capture_edges = {
        'FirA': [5, 6, 7, 8, 17, 18, 19, 20, 22, 23, 24, 25],
        'FirD': [20, 36, 52, 68, 92, 108, 124, 140, 157, 173, 189, 205],
        'FirF': [13, 21, 29, 37, 54, 62, 70, 78, 87, 95, 103, 111],
    }
    expected = [1, 8, 1, 72, 2047, -2048, 1, -1, 0, 0, 273, -273]
    for name in PLANS:
        rows = vectors(name)
        if deliveries(rows) != list(zip(capture_edges[name], expected, strict=True)):
            raise ValueError(name, deliveries(rows))
        yield name + '.cs', 'Book.EX178.' + name, PORTS, rows


if __name__ == '__main__':
    for _, model, _, data in cases():
        print(model, len(data) // 2, 'edges', deliveries(data))
