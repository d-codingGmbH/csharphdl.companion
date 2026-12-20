"""EX-191/192. Each source advances only when its own input is ready."""
from collections import deque

JOBS = [(0, 2047, -2048), (1, -2048, 2047), (2, 0, 1), (3, 17, 18)]
ANSWERS = [(0, 4095), (1, -4095), (2, -1), (3, -1)]


def simulate(depth, stalls, resets=()):
    stages = [None] * depth
    source = deque(JOBS)
    pending = deque()
    accepted, delivered = [], []
    for edge in range(10, 26):
        if edge in resets:
            stages = [None] * depth
            pending.clear()
            continue
        ready = edge not in stalls
        if ready and stages[-1] is not None:
            if stages[-1] != pending.popleft():
                raise ValueError((edge, stages))
            delivered.append((edge, stages[-1]))
        # Walk backwards. Never overwrite the old payload of a stalled stage.
        for i in reversed(range(depth)):
            ready = ready or stages[i] is None
            if ready:
                if i:
                    stages[i] = stages[i-1]
                elif source:
                    channel, x, offset = source.popleft()
                    accepted.append(edge)
                    pending.append(ANSWERS[channel])
                    stages[i] = (channel, x - offset)
                else:
                    stages[i] = None
    if pending or source or any(stages):
        raise ValueError("incomplete drain")
    return accepted, delivered


if __name__ == "__main__":
    print("EX-191", ANSWERS)
    for name, depth in (("R", 1), ("P", 2)):
        accepted, delivered = simulate(depth, set())
        if delivered != list(enumerate(ANSWERS, 10 + depth)):
            raise ValueError("latency")
        accepted, delivered = simulate(depth, {10, 11, 12, 14})
        if sum(edge < 13 for edge in accepted) != depth:
            raise ValueError("capacity")
        print("EX-192", name, "accepted", accepted, "delivered", delivered)
        _, after_reset = simulate(depth, {10, 11}, {12})
        if [row for edge, row in after_reset] != ANSWERS[depth:]:
            raise ValueError("reset")
