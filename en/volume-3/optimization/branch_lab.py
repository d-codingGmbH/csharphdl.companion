"""EX-201/202. Two experiments on the five-stage timing model, Python 3.10+."""
from dataclasses import dataclass

A, B, C = 0x10C, 0x14C, 0x18C
TARGET = {A: 0x100, B: 0x140, C: 0x1A0}
WINDOWS = {
    "loop": [(A, c == "T") for c in "TTTNTTTN"],
    "targets": [(A, True), (B, True)] * 4,
    "directions": [(A, True), (B, False)] * 4,
    "forward": [(C, True)] * 8,
}


@dataclass(frozen=True)
class Visit:
    pc: int
    taken: bool
    before: int
    wants_target: bool
    match: str
    predicted: int
    actual: int

    @property
    def redirect(self):
        return self.predicted != self.actual


def choose(pc, counters, btb):
    word = pc >> 2
    state = counters[word % len(counters)]
    tag, slot = divmod(word, len(btb))
    entry = btb[slot]
    hit = entry is not None and entry[0] == tag
    if hit and state >= 2:
        return entry[1]
    return pc + 4


def predict(window, policy="counter", counts=16, entries=16, stale=False):
    """Cold start. Every branch resolves before the next request in this trace."""
    if policy not in ("next", "back", "counter"):
        raise ValueError("policy")
    if any(n not in (16, 32) for n in (counts, entries)):
        raise ValueError("table size")
    if stale and window != "loop":
        raise ValueError("fault injection needs the loop")
    counters, btb = [1] * counts, [None] * entries
    visits = []
    for number, (pc, taken) in enumerate(WINDOWS[window], 1):
        word = pc >> 2
        index = word % counts
        tag, slot = divmod(word, entries)
        before = counters[index]
        if stale and number == 5:
            btb[slot] = (tag, 0x104)
        entry = btb[slot]
        match = "cold" if entry is None else "hit" if entry[0] == tag else "tag"
        hit = match == "hit"
        use = (policy == "counter" and before >= 2 or
               policy == "back" and hit and entry[1] < pc)
        if policy == "counter":
            predicted = choose(pc, counters, btb)
        else:
            predicted = entry[1] if hit and use else pc + 4
        actual = TARGET[pc] if taken else pc + 4
        visits.append(Visit(pc, taken, before, use, match, predicted, actual))
        # Count every resolved branch. Only taken branches install a target.
        if policy == "counter":
            counters[index] = min(3, before + 1) if taken else max(0, before - 1)
        if taken and policy != "next":
            btb[slot] = (tag, TARGET[pc])
    return visits


def cycles(visits):
    """Budget for 40 instructions, four fill/drain cycles, no other stalls."""
    if len(visits) != 8:
        raise ValueError("expected eight visits")
    return 44 + 2 * sum(v.redirect for v in visits)


def decide(ready, error, actual, predicted):
    if not ready:
        return "hold"
    if error:
        return "trap"
    if actual != predicted:
        return "redirect"
    return "advance"


@dataclass(frozen=True)
class Edge:
    cycle: int
    stages: tuple  # F, R, X, M, W just before this edge
    action: str
    events: tuple


ADD, LOAD, BRANCH, STORE, NOP = 0x104, 0x108, A, 0x110, 0x114
RAM = 0x10000000


def precise(reply=8, *, taken=True, fault=False, store_wait=0, wait_error=False,
            leak_store=False):
    """One bounded window. Stop fetching after 114. Log the restart address only."""
    if type(reply) is not int or reply < 6 or type(store_wait) is not int or store_wait < 0:
        raise ValueError("invalid edge or wait")
    stages = (NOP, STORE, BRANCH, LOAD, ADD)
    actual = TARGET[A] if taken else STORE
    rows = []
    for cycle in range(6, reply + store_wait + 6):
        f, r, x, m, w = stages
        events = []
        if w is not None:
            events.append(("retire", w))
            if w == ADD:
                events.append(("reg", 5, 9))
            if w == LOAD:
                events.append(("reg", 6, 41))
        action = "advance"
        if m == LOAD:
            ready = cycle == reply
            error = fault if ready else wait_error
            events.append(("read", RAM, ready, error))
            action = decide(ready, error, actual, STORE)
        elif m == STORE:
            events.append(("offer", RAM + 4, 42))
            if store_wait:
                store_wait -= 1
                action = "hold"
            else:
                events.append(("write", RAM + 4, 42))
        if action == "trap":
            events.append(("trap", LOAD, RAM))
            after = (None,) * 5
        elif action == "hold":
            after = f, r, x, m, None
        else:
            if x == BRANCH:
                events.append(("train", x, taken))
            if action == "redirect":
                events.append(("restart", actual))
                after = None, None, r if leak_store else None, x, m
            else:
                after = None, f, r, x, m
        rows.append(Edge(cycle, stages, action, tuple(events)))
        stages = after
        if not any(stages):
            return rows
    raise RuntimeError("window did not drain")


def events(rows, name):
    return [(row.cycle, *e[1:]) for row in rows for e in row.events if e[0] == name]


def verify(rows, reply, taken, fault, store_wait):
    """Derive the observable effects in program order, independently of stage shifts."""
    regs = [(6, 5, 9)]
    retired = [(6, ADD)]
    if not fault:
        regs.append((reply + 1, 6, 41))
        retired.extend([(reply + 1, LOAD), (reply + 2, BRANCH)])
    store = not taken and not fault
    accept = reply + 2 + store_wait
    if store:
        retired.extend([(accept + 1, STORE), (accept + 2, NOP)])
    expected = {
        "write": [(accept, RAM + 4, 42)] if store else [],
        "offer": [(t, RAM + 4, 42) for t in range(reply + 2, accept + 1)] if store else [],
        "trap": [(reply, LOAD, RAM)] if fault else [],
        "reg": regs,
        "retire": retired,
        "train": [] if fault else [(reply, BRANCH, taken)],
        "restart": [(reply, TARGET[A])] if taken and not fault else [],
    }
    for name, wanted in expected.items():
        seen = events(rows, name)
        if seen != wanted:
            raise ValueError(name, seen, wanted)


def main():
    print("window, counters, targets, cycles (next/back/counter)")
    for name in WINDOWS:
        for counts, entries in [(16, 16), (32, 16), (16, 32), (32, 32)]:
            times = [cycles(predict(name, p, counts, entries))
                     for p in ("next", "back", "counter")]
            print(name, counts, entries, *times)
    print("stale target, counter", cycles(predict("loop", stale=True)))
    for taken, fault in [(True, True), (True, False), (False, False)]:
        rows = precise(taken=taken, fault=fault, store_wait=2, wait_error=True)
        verify(rows, 8, taken, fault, 2)
        print("taken, fault", taken, fault)
        for row in rows:
            print(row.cycle, row.action, *row.events)
    try:
        verify(precise(leak_store=True), 8, True, False, 0)
    except ValueError as exc:
        if exc.args != ("write", [(10, RAM + 4, 42)], []):
            raise
        print("wrong-path store detected", exc.args)
    else:
        raise RuntimeError("missed wrong-path store")


if __name__ == "__main__":
    main()
