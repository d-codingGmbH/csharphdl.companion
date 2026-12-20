"""EX-195/196. Exhaust the finite handshake model for one or two registered slots.

A symbol carries a visible channel and a signed sample. Both output fields are
checked. Reset cancels every outstanding obligation, including a stalled offer.
This is a Python model check, not a proof of an RTL implementation.
"""
from collections import deque
from typing import NamedTuple


A, B, C = (0, -5), (1, 5), (0, 0)
ALPHABET = (A, B, C)
Token = tuple[int, int]


class Event(NamedTuple):
    offer: Token | None
    ready: bool
    reset: bool = False


class State(NamedTuple):
    slots: tuple                # physical order: input towards output
    expected: tuple             # (expected token, saturated age), oldest first
    held: Token | None          # source offer still awaiting acceptance


class Search(NamedTuple):
    states: int
    edges: int
    counterexample: tuple       # shortest event sequence, or empty
    violation: str


class Violation(Exception):
    pass


def initial(depth):
    if depth not in (1, 2):
        raise ValueError("one or two slots required")
    return State((None,) * depth, (), None)


def choices(state):
    yield Event(None, False, True)
    if state.held is None:
        offers = (None, A, B, C)
    else:
        offers = (state.held,)
    for offer in offers:
        for ready in (False, True):
            yield Event(offer, ready)


def registers(slots, event, broken=False):
    """Combinational input readiness and simultaneous register updates."""
    offer, ready, reset = event
    if reset:
        return False, None, (None,) * len(slots)
    item = None if offer is None else (offer[0], abs(offer[1]))
    free = slots[-1] is None or ready
    if len(slots) == 1:
        return free, slots[0], (item if free else slots[0],)
    front, back = slots
    accept = front is None or free
    following = (item if accept else front, front if free else back)
    if broken and front is not None and back is not None and ready and item is not None:
        following = following[::-1]  # deliberate exchange of the two survivors
    return accept, back, following


def ordered(slots):
    return tuple(word for word in reversed(slots) if word is not None)


def check(state, event, broken=False):
    """Check current offers, reference transfers and the next-state invariant."""
    slots, expected, held = state
    depth = len(slots)
    available, observed, following = registers(slots, event, broken)
    if event.reset:
        if available or observed is not None or ordered(following):
            raise Violation("reset boundary")
        return State(following, (), None)
    if event.offer not in (None, *ALPHABET) or (held is not None and event.offer != held):
        raise ValueError("source changed a pending offer or used an unknown symbol")
    # The independent reference uses ages and FIFO order, never register positions.
    visible = expected[0][0] if expected and expected[0][1] == depth else None
    if observed != visible:
        raise Violation("output validity, age or value")
    sent = visible is not None and event.ready
    if available != (len(expected) < depth or sent):
        raise Violation("input readiness")
    taken = available and event.offer is not None
    queue = [(v, min(age + 1, depth)) for v, age in expected[int(sent):]]
    if taken:
        channel, sample = event.offer
        queue.append(((channel, -sample if sample < 0 else sample), 1))
    pending = None if taken else event.offer
    if visible is not None and not event.ready and following[-1] != visible:
        raise Violation("lost held output")
    actual = ordered(following)
    if len(actual) != len(expected) + int(taken) - int(sent) or len(actual) > depth:
        raise Violation("balance")
    wanted = tuple(token for token, _ in queue)
    if actual != wanted:
        raise Violation(f"order: got {actual}, expected {wanted}")
    return State(following, tuple(queue), pending)


def path(parent, state):
    events = []
    while parent[state] is not None:
        state, event = parent[state]
        events.append(event)
    return tuple(reversed(events))


def explore(depth, broken=False):
    start = initial(depth)
    parent = {start: None}
    todo = deque([start])
    edges = 0
    while todo:
        state = todo.popleft()
        for event in choices(state):
            edges += 1
            try:
                nxt = check(state, event, broken)
            except Violation as exc:
                trace = path(parent, state) + (event,)
                return Search(len(parent), edges, trace, str(exc))
            if nxt not in parent:
                parent[nxt] = state, event
                todo.append(nxt)
    return Search(len(parent), edges, (), "")


def replay(depth, events, broken=False):
    """Show old slots, transfers, cancellations and new slots at every edge."""
    slots = initial(depth).slots
    held = None
    rows = []
    for edge, event in enumerate(events):
        offer, ready, reset = event
        taken = sent = None
        discarded = 0
        available, observed, following = registers(slots, event, broken)
        if reset:
            discarded = len(ordered(slots))
            held = None
        else:
            if offer not in (None, *ALPHABET) or (held is not None and offer != held):
                raise ValueError("illegal source")
            taken = offer if available else None
            sent = observed if ready else None
            held = None if available else offer
        rows.append((edge, slots, taken, sent, discarded, following))
        slots = following
    return rows


def example(depth):
    # Source pauses before B. At edges 2 and 3 the sink refuses delivery.
    events = [Event(A, True), Event(None, True), Event(B, False), Event(C, False)]
    events += [Event(C, True)] + [Event(None, True)] * 3
    return replay(depth, events)


def main():
    for depth in (1, 2):
        result = explore(depth)
        if result.counterexample:
            raise AssertionError(result)
        print(depth, "slots", result.states, "states", result.edges, "edges")
        for row in example(depth):
            print(row)
    bad = explore(2, broken=True)
    if not bad.counterexample:
        raise AssertionError("fault escaped")
    print("shortest failing path", bad.counterexample, bad.violation)
    for row in replay(2, bad.counterexample, broken=True):
        print(row)


if __name__ == "__main__":
    main()
