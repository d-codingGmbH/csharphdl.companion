"""LP-03, EX-178. Four interleaved channels and decimation by four.

An event is (channel, corrected 12-bit sample) or None for a pause. A result
is (channel, accepted index on that channel, exact sum, signed 12-bit output).
Product counts describe work at each acceptance, not hardware times.
"""
TAPS = tuple(range(1, 9)) + tuple(range(8, 0, -1))
MODES = ("full", "sym", "keep", "keep_sym", "phase", "pairs")


def _weights(taps):
    h = tuple(taps)
    if len(h) != 16 or any(type(v) is not int or not -128 <= v <= 127 for v in h):
        raise ValueError("16 signed 8-bit coefficients required")
    if h != h[::-1]:
        raise ValueError("symmetric coefficients required")
    return h


def _sample(event):
    c, x = event
    if type(c) is not int or c not in range(4):
        raise ValueError("channel outside 0..3")
    if type(x) is not int or not -2048 <= x <= 2047:
        raise ValueError("signed 12-bit sample required")
    return c, x


def convolution(events, taps=TAPS):
    """Complete independent reference. Directly index each channel's entire input."""
    h = _weights(taps)
    samples = [[] for _ in range(4)]
    results = []
    for event in events:
        if event is None:
            continue
        c, x = _sample(event)
        sequence = samples[c]
        n = len(sequence)
        sequence.append(x)
        total = 0
        for i in range(16):
            value = sequence[n-i] if n >= i else 0
            total += h[i] * value
        magnitude, remainder = divmod(abs(total), 64)
        magnitude += int(remainder >= 32)
        y = -magnitude if total < 0 else magnitude
        results.append((c, n, total, max(-2048, min(2047, y))))
    return results


def reference(events, taps=TAPS):
    return [row for row in convolution(events, taps) if row[1] % 4 == 3]


def phase_step(bank, r, x, h):
    """One of four histories advances. The other three stay put."""
    bank[r] = [x] + bank[r][:3]
    return sum(h[3-r+4*q] * bank[r][q] for q in range(4))


def pair_step(bank, r, x, h):
    bank[r] = [x] + bank[r][:3]
    if r < 2:
        return 0
    total = 0
    for q in range(4):
        pair = bank[r][q] + bank[3-r][3-q]
        total += h[3-r+4*q] * pair
    return total


def output(total):
    if not -(1 << 23) <= total < (1 << 23):
        raise OverflowError("signed 24-bit accumulator")
    rounded = (total + (31 if total < 0 else 32)) >> 6
    return min(2047, max(-2048, rounded))


def run(events, mode="pairs", taps=TAPS):
    """Return retained results and products per event. 'wrong' is a deliberate fault."""
    if mode not in MODES and mode != "wrong":
        raise ValueError("unknown mode")
    h = _weights(taps)
    count, partial = [0]*4, [0]*4
    distributed = mode in ("phase", "pairs", "wrong")
    if distributed:
        banks = [[[0]*4 for _ in range(4)] for _ in range(4)]
    else:
        windows = [[0]*16 for _ in range(4)]
    results, products = [], []
    for event in events:
        if event is None:
            products.append(0)
            continue
        c, x = _sample(event)
        n = count[c]
        r = n % 4
        count[c] += 1
        if distributed:
            bank = banks[c]
            if mode == "pairs":
                term = pair_step(bank, r, x, h)
                products.append(4 if r >= 2 else 0)
            elif mode == "phase":
                term = phase_step(bank, r, x, h)
                products.append(4)
            else:
                # Deliberately use the arrival phase as the coefficient phase.
                bank[r] = [x] + bank[r][:3]
                term = sum(h[r+4*q] * bank[r][q] for q in range(4))
                products.append(4)
            partial[c] = (0 if r == 0 else partial[c]) + term
            if r != 3:
                continue
            total = partial[c]
        else:
            window = windows[c] = [x] + windows[c][:15]
            if mode in ("keep", "keep_sym") and r != 3:
                products.append(0)
                continue
            if mode in ("sym", "keep_sym"):
                total = sum(h[i] * (window[i] + window[15-i]) for i in range(8))
                products.append(8)
            else:
                total = sum(a*b for a, b in zip(h, window, strict=True))
                products.append(16)
        y = output(total)
        if r == 3:
            results.append((c, n, total, y))
    return results, products


def impulse():
    """LP-03 channel order with a unit-scaled impulse in channel 0 and two pauses."""
    events = [(c, 64 if c == n == 0 else 0) for n in range(16) for c in range(4)]
    events[8:8] = [None, None]
    return events


def main():
    events = impulse()
    target = reference(events)
    for mode in (*MODES, "wrong"):
        rows, costs = run(events, mode)
        values = [y for c, n, total, y in rows if c == 0]
        if (rows == target) != (mode != "wrong"):
            raise AssertionError(mode)
        print(mode, "products", sum(costs), "peak", max(costs), "channel 0", values)
    for x, tap in [(-8, 1), (16, 1), (-2048, -128), (2047, -128)]:
        events = [(0, x)] * 16
        h = (tap,) * 16
        rows, _ = run(events, "pairs", h)
        if rows != reference(events, h):
            raise AssertionError("rounding or saturation")
        print("sample", x, "tap", tap, "first and last", rows[0], rows[-1])


if __name__ == "__main__":
    main()
