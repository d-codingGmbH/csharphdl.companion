"""EX-171 to EX-176. Phase traces, boundary toggles and specified power profiles."""
import csv
from fractions import Fraction
from io import StringIO
import json
from pathlib import Path

PROGRAM = json.loads((Path(__file__).resolve().parents[1] /
                      'core/serial.json').read_text())
VARIANTS = ('LP-02', 'LP-02-A', 'LP-02-B', 'LP-02-C')


def phase_trace(variant, waits):
    """One row at edge zero, then the state reached at each edge, including the final fetch."""
    if variant not in VARIANTS or waits < 0:
        raise ValueError('invalid phase configuration')
    trace = StringIO()
    out = csv.writer(trace)
    out.writerow(['edge', 'phase', 'retired'])
    out.writerow([0, '000', 0])
    edge = retired = 0
    for op in PROGRAM['path']:
        if op['op'] == 'EBREAK':
            break
        states = [1] if variant in ('LP-02', 'LP-02-B') else []
        states.append(2)
        if 'address' in op:
            states.extend([3] * (1 + (waits if op['pc'] == PROGRAM['storePC'] else 0)))
            if variant in ('LP-02', 'LP-02-A'):
                states.append(4)
        for state in states + [5, 0]:
            edge += 1
            retired += int(state == 0)
            out.writerow([edge, format(state, '03b'), retired])
    return trace.getvalue()


def phase_count(text):
    rows = list(csv.DictReader(StringIO(text)))
    if not rows or rows[0] != {'edge': '0', 'phase': '000', 'retired': '0'}:
        raise ValueError('missing reset boundary')
    previous = transitions = done = 0
    for n, row in enumerate(rows[1:], 1):
        p = row['phase']
        if int(row['edge']) != n or len(p) != 3 or set(p) - set('01') or int(p, 2) > 5:
            raise ValueError('malformed trace')
        state = int(p, 2)
        done += int(previous == 5 and state == 0)
        if done != int(row['retired']):
            raise ValueError('retirement mismatch')
        transitions += (previous ^ state).bit_count()
        previous = state
    if done != 11 or previous != 0:
        raise ValueError('wrong work window')
    return len(rows) - 1, transitions


def toggles(values):
    return sum((a ^ b).bit_count() for a, b in zip(values, values[1:]))


def switching(samples, enable, isolate):
    """The register starts at zero. Other signals start at the first sample."""
    if len(samples) != len(enable) or any(not 0 <= v < 256 for v in samples):
        raise ValueError('invalid samples')
    operands = [v if live or not isolate else 0 for v, live in zip(samples, enable)]
    products = [3*x for x in operands]
    q, outputs = [0], []
    for value, live in zip(products, enable):
        q.append(value if live else q[-1])
        if live:
            outputs.append(q[-1])
    return tuple(map(toggles, (samples, operands, products, q))), outputs


def vcd_enable(text):
    """Read the specific single-signal, binary, 1 ns excerpt in EX-175 only."""
    lines = text.strip().splitlines()
    if lines[:5] != ['$timescale 1 ns $end', '$scope module top $end',
                     '$var wire 1 ! en $end', '$upscope $end', '$enddefinitions $end']:
        raise ValueError('unexpected header')
    duration = [0, 0]
    prev = time = None
    count = 0
    for line in lines[5:]:
        if line.startswith('#'):
            stamp = int(line[1:])
            if time is None:
                if stamp != 0:
                    raise ValueError('window must start at zero')
            elif stamp <= time or prev is None:
                raise ValueError('timestamp sequence')
            else:
                duration[prev] += stamp - time
            time = stamp
        elif time is not None and line in ('0!', '1!'):
            value = int(line[0])
            count += int(prev is not None and prev != value)
            prev = value
        else:
            raise ValueError('unknown value or signal')
    if time != 40 or not lines[-1].startswith('#'):
        raise ValueError('missing window end')
    return duration[0], duration[1], count


def energy(pieces, results, *, wakes=0, cost=0):
    """Contiguous segments (duration/ms, total power/mW). Return microjoules."""
    if results < 0 or wakes < 0 or cost < 0 or sum(t for t, _ in pieces) != 10:
        raise ValueError('invalid work or window')
    if any(t <= 0 or p < 0 for t, p in pieces):
        raise ValueError('invalid segment')
    total = sum(Fraction(t)*p for t, p in pieces) + wakes*cost
    return total, total/results if results else None


def run():
    for waits in (2, 8):
        for variant in VARIANTS:
            cycles, changes = phase_count(phase_trace(variant, waits))
            print('EX-171', variant, waits, cycles, changes, Fraction(changes, cycles))
    for samples in ([0, 255]*5, [255]*10):
        for isolate in (False, True):
            print('EX-174', samples[0], isolate, switching(samples, [1]+[0]*8+[1], isolate))
    print('EX-175', vcd_enable(Path(__file__).with_name('enable.vcd').read_text()))
    for pieces, results, wakes in [
            ([(10, 20)], 0, 0), ([(8, 60), (2, 20)], 100, 0),
            ([(4, 90), (6, 20)], 100, 0), ([(10, 90)], 250, 0),
            ([(4, 90), (6, 20)], 100, 1),
            ([(1, 90), (1, 20)]*3 + [(1, 90), (3, 20)], 100, 4)]:
        total, per = energy(pieces, results, wakes=wakes, cost=12)
        print('EX-176', results, wakes, 'uJ', total, 'uJ/result', per)


if __name__ == '__main__':
    run()
