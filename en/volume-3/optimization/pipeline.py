"""EX-199 to EX-202. Arithmetic checks for the five-stage timing model."""
from itertools import product


def group_cycles(n):
    """Last occupied cycle for n consecutive independent groups."""
    if n < 1:
        raise ValueError("positive group count required")
    return 1 + 6 * n, 4 + 5 * n


def forward(src, writers, registers, skip_busy=False):
    """Scan (destination, next value) pairs, youngest first. None means busy."""
    if src == 0:
        return 0
    for dest, value in writers:
        if src == dest:
            if skip_busy and value is None:  # Deliberate fault in EX-200.
                continue
            return value
    return registers[src]


def add_result(a_dest=5, a_value=9, skip_busy=False):
    """B overwrites x5. Resolve both sources in R, revisiting after a wait."""
    registers = {2: 1, 5: 0}
    writers = [(5, None), (a_dest, a_value)]
    first = forward(5, writers, registers, skip_busy)
    if first is None:
        writers[0] = (5, 41)
        first = forward(5, writers, registers)
    second = forward(2, writers, registers)
    return first + second


def store_trace(load_wait, store_wait, value):
    """Accepted load response at the end of 5 + load_wait. Base address 256."""
    if min(load_wait, store_wait) < 0:
        raise ValueError("negative wait")
    response = 5 + load_wait
    add_x = response + 1
    store_x = add_x + 1
    rows = []
    for i in range(store_wait + 1):
        ready = i == store_wait
        rows.append((store_x + 1 + i, 260, value, ready, ready))
    return rows


def check_store(rows, load_wait, store_wait, value):
    first = 8 + load_wait
    last = first + store_wait
    if len(rows) != store_wait + 1:
        raise ValueError("offer count")
    for i, row in enumerate(rows):
        t, address, data, ready, write = row
        if t != first + i or (address, data) != (260, value):
            raise ValueError("offer", t)
        if ready != (t == last) or write != ready:
            raise ValueError("transfer", t)
    return last + 1


def predict(outcomes, start=1):
    """Return state before each branch, prediction, and total misses."""
    if start not in range(4):
        raise ValueError("two-bit state")
    state, before, guesses, misses = start, [], [], 0
    for actual in outcomes:
        if actual not in ("T", "N"):
            raise ValueError("branch direction")
        guess = "T" if state >= 2 else "N"
        before.append(state)
        guesses.append(guess)
        misses += actual != guess
        state = min(3, state + 1) if actual == "T" else max(0, state - 1)
    return before, "".join(guesses), misses


def window_cycles(misses):
    return 40 + 4 + 2 * misses


def fetch_trace(late, miss_flush=False):
    if late < 7 or late in (9, 11):
        raise ValueError("response slot")
    replies = {late: (0, "fault"), 9: (2, "104"),
               11: (1, "100")}
    busy, order, held, output = set(), [], {}, []
    for t in range(6, max(14, late) + 1):
        if order and order[0] in held:
            slot = order.pop(0)
            output.append((t, held.pop(slot)))
        if t <= 8:
            slot = t - 6
            busy.add(slot)
            if t != 6 or miss_flush:
                order.append(slot)
        if t in replies:
            slot, word = replies[t]
            busy.remove(slot)
            if slot in order:
                held[slot] = word
    return output, busy, order, held


def main():
    def expect(actual, wanted):
        if actual != wanted:
            raise ValueError(f"{actual!r} != {wanted!r}")
        return actual

    print("EX-199 short, long", expect(group_cycles(8), (49, 44)))
    expect(group_cycles(3), (19, 19))
    print("EX-200 correct, skip busy",
          expect((add_result(), add_result(skip_busy=True)), (42, 10)))
    expect(add_result(a_value=17, skip_busy=True), 18)
    value = expect(add_result(a_dest=2, a_value=7), 48)
    detected = 0
    for load, store in product(range(4), repeat=2):
        rows = store_trace(load, store, value)
        expect(check_store(rows, load, store, 48), 9 + load + store)
        # Make the RAM write on every offer, even while stalled.
        broken = [(*row[:-1], True) for row in rows]
        try:
            check_store(broken, load, store, 48)
        except ValueError as fault:
            expect(fault.args, ("transfer", 8 + load))
            detected += 1
        else:
            expect(store, 0)
    rows = store_trace(2, 3, value)
    print("D offers", rows, "W", expect(check_store(rows, 2, 3, 48), 14))
    print("D repeated write detected", expect(detected, 12), "of 16")

    outcomes = "TTTNTTTN"
    before, guesses, misses = predict(outcomes)
    expect(before, [1, 2, 3, 3, 2, 3, 3, 3])
    expect(guesses, "NTTTTTTT")
    fixed = outcomes.count("T")
    print("EX-201 counter, always N", expect((misses, fixed), (3, 6)),
          "cycles", expect((window_cycles(misses), window_cycles(fixed)), (50, 56)))
    expect(predict(outcomes, 3)[2], 2)
    expect(predict("TNTN")[2], 4)
    for late in (7, 8, 10, 12, 13, 14):
        result = fetch_trace(late)
        expect(result, ([(12, "100"), (13, "104")], set(), [], {}))
        print("EX-202 stale reply", late, "delivered", result[0])
    fault = fetch_trace(10, miss_flush=True)[0][0]
    print("EX-202 missed redirect", expect(fault, (11, "fault")))


if __name__ == "__main__":
    main()
