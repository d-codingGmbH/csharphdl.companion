"""EX-155 and EX-196. Exhaust a direct arbiter with a bounded or unrestricted sink."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class State:
    turn: int = 0
    lock: int | None = None
    pending: int = 0
    gap: int = 0


START = State()


@dataclass(frozen=True)
class Edge:
    offer: int
    ready: bool
    chosen: int | None
    after: State
    reset: bool = False

    @property
    def taken(self):
        return self.chosen if self.ready and not self.reset else None


def choose(first, mask, n):
    for offset in range(n):
        i = (first + offset) % n
        if mask & (1 << i):
            return i
    return None


def transitions(state, n, k, fixed=False, forget=False):
    """Emit one reset case, then all legal active inputs for this control state."""
    yield Edge(0, False, None, START, reset=True)
    for mask in range(1 << n):
        if mask & state.pending != state.pending:
            continue
        winner = state.lock
        if winner is None or forget:
            winner = choose(state.turn, mask, n)
        for ready in (False, True):
            if k is not None and not ready and state.gap + 1 == k:
                continue
            gap = 0 if ready or k is None else state.gap + 1
            hold, rest, turn = winner, mask, state.turn
            if ready and winner is not None:
                hold, rest = None, mask & ~(1 << winner)
                turn = 0 if fixed else (winner + 1) % n
            yield Edge(mask, ready, winner, State(turn, hold, rest, gap))


def safety(state, edge, n):
    """Check offer, grant and retention without imposing a priority policy."""
    if edge.reset:
        if edge.after != START or edge.chosen is not None or edge.taken is not None:
            raise ValueError("reset")
        return
    if state.lock is not None and edge.chosen != state.lock:
        raise ValueError("selection changed", state, edge)
    selected = 0 if edge.chosen is None else 1 << edge.chosen
    if (edge.offer & state.pending != state.pending or
            bool(edge.offer) != bool(selected) or selected & edge.offer != selected):
        raise ValueError("offer")
    pending = edge.offer ^ (selected if edge.ready else 0)
    if pending != edge.after.pending:
        raise ValueError("source retention")
    locked = None if edge.ready else edge.chosen
    if locked != edge.after.lock or edge.after.turn not in range(n):
        raise ValueError("selection retention")


def explore(n=3, k=3, *, fixed=False, forget=False):
    """Breadth-first search. No fixed trace length."""
    if type(n) is not int or n < 1 or (k is not None and (type(k) is not int or k < 1)):
        raise ValueError("positive channel count and service interval required")
    graph = {}
    seen = {START}
    todo = deque([START])
    while todo:
        state = todo.popleft()
        graph[state] = tuple(transitions(state, n, k, fixed, forget))
        for edge in graph[state]:
            safety(state, edge, n)
            if edge.after not in seen:
                seen.add(edge.after)
                todo.append(edge.after)
    return graph


def remaining(graph, source, limit):
    bit = 1 << source
    states = {s for s in graph if not (s.pending & bit)}
    counts = []
    for _ in range(limit):
        states = {e.after for s in states for e in graph[s]
                  if e.after.pending & bit}
        counts.append(len(states))
    return counts


class Starvation(Exception):
    """A repeatable nonempty walk that keeps the same request outstanding."""

    def __init__(self, source, loop):
        self.source = source
        self.loop = loop
        super().__init__(source, loop)


def longest(graph, source):
    """Longest reset-free first-offer-to-acceptance witness, both ends inclusive."""
    bit = 1 << source
    done, stack, visiting = {}, [], {}

    def continuation(state):
        if state in done:
            return done[state]
        if state in visiting:
            raise Starvation(source, tuple(stack[visiting[state]:]))
        visiting[state] = len(stack)
        best = ()
        for edge in graph[state]:
            if edge.reset:
                continue
            stack.append((state, edge))
            tail = () if edge.taken == source else continuation(edge.after)
            if len(tail) + 1 > len(best):
                best = (stack[-1],) + tail
            stack.pop()
        del visiting[state]
        done[state] = best
        return best

    best = ()
    for state, edges in graph.items():
        if state.pending & bit:
            continue
        for edge in edges:
            if edge.reset or not edge.offer & bit:
                continue
            tail = () if edge.taken == source else continuation(edge.after)
            if len(tail) + 1 > len(best):
                best = ((state, edge),) + tail
    if not best:
        raise ValueError("no first offer")
    return best


def main():
    for k in (1, 2, 3, 4):
        graph = explore(k=k)
        bounds = [len(longest(graph, i)) for i in range(3)]
        print("K, states, transitions, bounds", k, len(graph), sum(map(len, graph.values())), bounds)
        if bounds != [3*k] * 3:
            raise AssertionError("incorrect service bound")
    print("still waiting for C after each edge", remaining(explore(), 2, 9))
    for mode in ({"fixed": True, "k": 1}, {"k": None}):
        try:
            longest(explore(**mode), 2)
        except Starvation as failure:
            print("cycle", mode, failure.loop)
        else:
            raise AssertionError("missing cycle")
    try:
        explore(forget=True)
    except ValueError as failure:
        if failure.args[0] != "selection changed":
            raise
        print("safety failure", failure)
    else:
        raise AssertionError("missing hold violation")


if __name__ == "__main__":
    main()
