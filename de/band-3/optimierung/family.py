"""EX-193–198. Generate and check a family of elastic magnitude pipelines."""
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Design:
    width: int
    lanes: int
    depth: int

    def __post_init__(self):
        for v, choices in zip((self.width, self.lanes, self.depth),
                              ((8, 12, 16), (1, 2, 4), (1, 2))):
            if type(v) is not int or v not in choices:
                raise ValueError(f"{v!r} outside {choices}")
        if self.width * self.lanes > 48:
            raise ValueError("port width exceeds 48")
        if self.state > 100:
            raise ValueError("state exceeds 100")

    @property
    def state(self):
        return (self.width * self.lanes + 1) * self.depth

    def pack(self, samples):
        bound = 1 << (self.width - 1)
        if len(samples) != self.lanes or any(not -bound <= x < bound for x in samples):
            raise ValueError("input lanes")
        return sum((x % (2 * bound)) << (i * self.width) for i, x in enumerate(samples))

    def generate(self):
        # Capture the fixed slice boundaries once, before the first transaction.
        w = self.width
        mask = (1 << w) - 1
        def lane(shift):
            def evaluate(word):
                u = (word >> shift) & mask
                value = (-u & mask) if u >> (w - 1) else u
                return value << shift
            return evaluate
        cells = [lane(w * i) for i in range(self.lanes)]
        stages = [None] * self.depth

        def step(word, ready, reset):
            if word is not None and not 0 <= word < 1 << (w * self.lanes):
                raise ValueError("input bits")
            old = stages[:]
            if reset:
                stages[:] = [None] * self.depth
                return False, None
            enable = ready
            for i in reversed(range(self.depth)):
                enable = enable or old[i] is None
                if enable:
                    if i:
                        stages[i] = old[i-1]
                    else:
                        stages[i] = None if word is None else sum(c(word) for c in cells)
            return enable, old[-1]
        return step

    def reference(self, word):
        # Independent arithmetic base conversion and two's complement decoding.
        base, result = 2 ** self.width, 0
        for i in range(self.lanes):
            word, digit = divmod(word, base)
            result += abs(digit - base if digit >= base // 2 else digit) * base ** i
        return result


@dataclass(frozen=True)
class Pins:
    word: int | None
    accept_ready: bool
    visible: int | None
    ready: bool
    reset: bool


def run(design, words, blocked=(), resets=()):
    step = design.generate()
    source = iter(words)
    word = next(source, None)
    trace = []
    limit = max((*blocked, *resets, 0)) + len(words) + design.depth + 2
    for edge in range(limit):
        ready, reset = edge not in blocked, edge in resets
        space, value = step(word, ready, reset)
        trace.append(Pins(word, space, value, ready, reset))
        if space and word is not None:
            word = next(source, None)
    if word is not None:
        raise ValueError("input timeout")
    return trace


def check(design, trace):
    expected, delivered, held = [], [], None
    free, pending = 0, None
    for edge, pins in enumerate(trace):
        if pins.reset:
            expected.clear()
            held, free, pending = None, 0, None
            continue
        if pending is not None and pins.word != pending:
            raise ValueError(f"source changed at {edge}")
        pending = None if pins.accept_ready else pins.word
        if held is not None and pins.visible != held:
            raise ValueError(f"unstable at {edge}")
        free = free + 1 if pins.ready else 0
        if pins.visible is not None:
            if not expected or pins.visible != expected[0][1]:
                raise ValueError(f"unexpected value at {edge}")
            if edge - expected[0][0] < design.depth:
                raise ValueError(f"too early at {edge}")
            if pins.ready:
                delivered.append((edge, pins.visible))
                expected.pop(0)
        if expected and min(free, edge - expected[0][0]) >= design.depth:
            raise ValueError(f"late at {edge}")
        if pins.accept_ready and pins.word is not None:
            expected.append((edge, design.reference(pins.word)))
        if len(expected) > design.depth:
            raise ValueError(f"overflow at {edge}")
        held = None if pins.ready else pins.visible
    if expected:
        raise ValueError("missing output")
    return delivered


def sweep():
    for w, p, d in product((8, 12, 16), (1, 2, 4), (1, 2)):
        if w * p > 48:
            continue
        design = Design(w, p, d)
        words = [design.pack([x] + list(range(1, p))) for x in
                 (0, -1, 2, -3, 5, -(2 ** (w-1)), 2 ** (w-1) - 1)]
        for stalls in range(64):
            pattern = [i for i in range(6) if stalls >> i & 1]
            trace = run(design, words, pattern)
            if [x for t, x in check(design, trace)] != [design.reference(x) for x in words]:
                raise ValueError("sequence")
        check(design, run(design, words, (1, 2), (2,)))
        yield design


if __name__ == "__main__":
    for design in sweep():
        print(design, "state", design.state)
    for d in (1, 2):
        device = Design(12, 1, d)
        pins = run(device, [device.pack([x]) for x in (-3, 5, -2)], (1, 2))
        print(d, [i for i, p in enumerate(pins) if p.word is not None and p.accept_ready],
              check(device, pins))
