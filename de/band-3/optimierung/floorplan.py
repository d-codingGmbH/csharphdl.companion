"""Two lanes, a cut with limited capacity and four adjacent carry sites per lane.

A paper model. Columns are names, not FPGA coordinates. Every independent
signal crossing the cut needs at least one track, regardless of fanout.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import permutations, product


SIDES = ("W", "E")  # Lane A starts and ends in W, lane B in E.
BASE = {"W0": (0, 1, 2, 4, 5), "E0": tuple(range(8))}
EXTRA = {"W1": (1, 2, 3, 4)}
CAPACITY = 32


@dataclass(frozen=True)
class Chain:
    column: str
    start: int

    @property
    def sites(self):
        return {(self.column, y) for y in range(self.start, self.start + 4)}


def chains(columns):
    for name, rows in columns.items():
        free = set(rows)
        for start in sorted(free):
            if all(y in free for y in range(start, start + 4)):
                yield Chain(name, start)


def layouts(wide=False):
    """Enumerate all distinct placements, including overloaded cuts."""
    columns = {**BASE, **EXTRA} if wide else BASE
    for a, b in permutations(chains(columns), 2):
        if a.sites.isdisjoint(b.sites):
            for dsp in permutations(SIDES):
                yield dsp, (a, b)


def control(replicate):
    """Return nets as (width, source side, sink sides including repeats)."""
    if replicate:
        yield 1, "W", ("W", "E")  # next value to the two D inputs
        for side in SIDES:
            yield 1, side, (side,) * 32
    else:
        yield 1, "W", ("W",)
        yield 1, "W", ("W",) * 32 + ("E",) * 32


def nets(dsp, pair, replicate=False):
    yield 6, "W", ("E",)  # unrelated signals
    yield from control(replicate)
    for home, mul, chain in zip(SIDES, dsp, pair):
        add = chain.column[0]
        yield 16, home, (mul,)
        yield 24, mul, (add,)
        yield 12, add, (home,)


def demand(bundles):
    total = 0
    for width, source, sinks in bundles:
        if any(s != source for s in sinks):
            total += width
    return total


def distribution(wide, replicate=False):
    return Counter(demand(nets(dsp, pair, replicate))
                   for dsp, pair in layouts(wide))


def main():
    for wide, replicate in product((False, True), repeat=2):
        histogram = distribution(wide, replicate)
        feasible = sum(n for load, n in histogram.items() if load <= CAPACITY)
        print("wide", wide, "copies", replicate, "placements", sum(histogram.values()),
              "meet cut", feasible, "demand:count", sorted(histogram.items()))
    for replicate in (False, True):
        controls = list(control(replicate))
        print("copies", replicate, "fanout", [len(pins) for _, _, pins in controls],
              "control crossings", demand(controls))


if __name__ == "__main__":
    main()
