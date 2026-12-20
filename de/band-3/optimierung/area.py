"""EX-163 through EX-170. Logical costs and edge schedules, not FPGA counts."""
from collections import Counter
from itertools import combinations


def schedule(jobs, units, halt=()):
    """Two latency-two products, then a registered sum. Halt freezes every stage."""
    if units not in (1, 2):
        raise ValueError('one or two multipliers')
    results, issued, returned = [], {}, {}
    edge = step = 0
    stride = 2 // units
    while len(results) < len(jobs):
        if edge not in halt:
            for tag, (a, b, c, d) in enumerate(jobs):
                if step == stride * tag:
                    issued[tag] = edge
                for index, value in enumerate((a*c, b*d)):
                    if step == stride * tag + index // units + 2:
                        returned[tag, index] = value
                if step == stride * (tag+1) + 2:
                    results.append((issued[tag], edge, returned[tag, 0] + returned[tag, 1]))
            step += 1
        edge += 1
    return results


def correction(x, offset, gain):
    if gain not in (1, 2, 4) or not all(-2048 <= v <= 2047 for v in (x, offset)):
        raise ValueError('input contract')
    p = (x - offset) * gain
    word = p & 0x7fff
    top = word >> 11
    if top not in (0, 15):
        return -2048 if word >> 14 else 2047
    return (word & 2047) - (word & 2048)


def display(z):
    numerator = (z << 3) + (z << 2) + z
    magnitude = (abs(numerator) + 16) >> 5
    return -magnitude if numerator < 0 else magnitude


def bank_rounds(addresses):
    """One read per bank and cycle. Each request consumes one port."""
    return max(Counter(a % 4 for a in addresses).values(), default=0)


def ring(new_word=False, stall_full=False):
    """Read requests 4 through 8. The sink guarantees acceptance one cycle later."""
    mem = [None] * 4
    r = w = fill = 0
    pending = None
    source = iter('ABCDE')
    offer = next(source)
    responses, accepted, levels = {}, {}, []
    for edge in range(10):
        if pending is not None:
            responses[edge] = pending
        pop = 4 <= edge <= 8 and fill > 0
        push = offer is not None and (fill < 4 or (pop and not stall_full))
        pending = mem[r] if pop else None
        if push:
            if pop and w == r and new_word:
                pending = offer
            mem[w] = offer
            accepted[offer] = edge
            offer = next(source, None)
            w = (w + 1) % 4
        if pop:
            r = (r + 1) % 4
        fill += int(push) - int(pop)
        levels.append(fill)
    return accepted, responses, levels


CODES = {'binary': (0, 1, 2, 3), 'Gray': (0, 1, 3, 2), 'one-hot': (1, 2, 4, 8)}


def faults(patterns, flips):
    width = max(patterns).bit_length()
    for start in patterns:
        for bits in combinations(range(width), flips):
            value = start ^ sum(1 << b for b in bits)
            yield start, value, value not in patterns


def run():
    jobs = [(3, 5, 7, 2), (4, 1, 6, 9)]
    for units in (1, 2):
        for halt in ((), (2, 3)):
            rows = schedule(jobs, units, halt)
            print('EX-163/164', units, halt, rows, 'last ns', rows[-1][1]*(6-units))
    for g in (1, 2, 4):
        print('EX-165', g, sum(not -2048 <= d*g <= 2047 for d in range(-4095, 4096)))
    errors = Counter(abs(5*display(z) - 2*z) for z in range(-2048, 2048))
    print('EX-166 maximum absolute error', max(errors)/5, 'count', errors[max(errors)])
    for addresses in ((5, 9, 13), (5, 6, 7)):
        print('EX-167', addresses, bank_rounds(addresses))
    for new_word, stall in ((False, False), (True, False), (False, True), (True, True)):
        print('EX-168 new/stall', new_word, stall, ring(new_word, stall))
    for name, codes in CODES.items():
        switches = sum((x ^ y).bit_count() for x, y in zip(codes, codes[1:] + codes[:1]))
        print('EX-169/170', name, switches, [Counter(t[2] for t in faults(codes, k)) for k in (1, 2)])


if __name__ == '__main__':
    run()
