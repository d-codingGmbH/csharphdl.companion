"""EX-185/186. An illustrative two-stage timing budget in integer picoseconds.

Artificial delay bounds, not vendor characterization or timing constraints.
The phase graph verifies the assumed enable protocol independently of timing.
"""
from collections import deque
from typing import NamedTuple


PERIOD = 4000
CLOCKS = (200, 550, 350)
CQ_MIN, CQ_MAX = 80, 300
SETUP, HOLD = 180, 90
U_SETUP, U_HOLD = 120, 50
G1, G2, G3 = (160, 3400), (60, 600), (360, 2300)
SMALL = (270, 310)
LARGE = (300, 500)


class Budget(NamedTuple):
    early: int
    late: int
    hold_limit: int
    setup_limit: int

    @property
    def hold(self):
        return self.early - self.hold_limit

    @property
    def setup(self):
        return self.setup_limit - self.late


def limits(launch, capture, data, setup_gap, hold_gap=0,
           u_setup=U_SETUP, u_hold=U_HOLD):
    """Edge gaps use ideal clock times relative to the launching edge."""
    lo, hi = data
    if not 0 <= lo <= hi or min(u_setup, u_hold) < 0:
        raise ValueError("delay interval or uncertainty")
    if setup_gap <= 0 or hold_gap > 0:
        raise ValueError("capture edge order")
    early = launch + CQ_MIN + lo
    late = launch + CQ_MAX + hi
    hold_limit = capture + hold_gap + HOLD + u_hold
    setup_limit = capture + setup_gap - SETUP - u_setup
    return Budget(early, late, hold_limit, setup_limit)


def chain(*blocks):
    """Add early and late bounds separately for the serial model."""
    return sum(b[0] for b in blocks), sum(b[1] for b in blocks)


def stages(retime=False, delay=(0, 0), period=PERIOD, clocks=CLOCKS):
    a, b, c = clocks
    if not 0 <= delay[0] <= delay[1]:
        raise ValueError("invalid inserted delay")
    if retime:
        first, second = G1, chain(G2, G3)
    else:
        first, second = chain(G1, G2), G3
    return (limits(a, b, chain(first, delay), period),
            limits(b, c, second, period))


def verify_move():
    """Illustrative 8-bit truth functions, independent of the assumed delays."""
    def g1(x):
        return (3*x) % 256

    def g2(x):
        return ((x << 1) & 255) | (x >> 7)

    def g3(x):
        return x ^ (x >> 1)

    if g2(0) != 0:
        raise AssertionError("reset")
    for a in range(256):
        for moved_b in range(256):
            old_b = g2(moved_b)
            old_next, old_c = g2(g1(a)), g3(old_b)
            new_next, new_c = g1(a), g3(g2(moved_b))
            if old_next != g2(new_next) or old_c != new_c:
                raise AssertionError((a, moved_b))
    return 256 * 256


def opposite(high, period=PERIOD):
    """Rising launch, falling capture. Hold protects the preceding falling edge."""
    if not 0 < high < period:
        raise ValueError("clock duty")
    return limits(0, 0, (120, 1300), high, high - period)


def multicycle(periods):
    if periods not in (1, 2):
        raise ValueError("use one or two rising-edge intervals")
    return limits(0, 0, (180, 6500), periods * PERIOD)


def phase_step(state, action, fault=None):
    """State is (phase, age before this edge). Age 0 means no valid result yet."""
    phase, age = state
    if action == "reset":
        return (0, 0)
    if action not in ("run", "pause"):
        raise ValueError("unknown control")
    enable = action == "run"
    launch = enable and (phase == 0 or fault == "overwrite")
    capture = enable and (phase == 0 or fault == "early")
    if age == 1 and (capture or launch):
        raise ValueError("intervening access")
    if launch != capture:
        raise ValueError("unpaired register enables")
    next_age = 1 if launch else (min(age + 1, 2) if age else 0)
    return (1 - phase if enable else phase, next_age)


def verify_enable(fault=None):
    """Reachability with arbitrary pauses and reset. Return a shortest violation."""
    if fault not in (None, "early", "overwrite"):
        raise ValueError("fault")
    root = (0, 0)
    todo = deque([(root, ())])
    seen = {root}
    edges = 0
    while todo:
        state, path = todo.popleft()
        for action in ("reset", "pause", "run"):
            edges += 1
            try:
                successor = phase_step(state, action, fault)
            except ValueError:
                return seen, edges, path + (action,)
            if successor not in seen:
                seen.add(successor)
                todo.append((successor, path + (action,)))
    return seen, edges, ()


def main():
    print("retiming transitions", verify_move())
    for name, retime, delay in [("base", False, (0, 0)), ("delay", False, SMALL),
                                ("move", True, (0, 0)), ("too long", True, LARGE),
                                ("both", True, SMALL)]:
        for path, row in zip(("AB", "BC"), stages(retime, delay)):
            print(name, path, *row, "setup", row.setup, "hold", row.hold)
    for n in (1, 2):
        row = multicycle(n)
        print(n, "periods", "setup", row.setup, "hold", row.hold)
    for high in (1600, 2000):
        row = opposite(high)
        print("falling at", high, "setup", row.setup, "hold", row.hold)
    for fault in (None, "early", "overwrite"):
        seen, edges, path = verify_enable(fault)
        print("protocol", fault, sorted(seen), edges, "counterexample", path)
        if bool(path) != bool(fault):
            raise AssertionError("protocol check")


if __name__ == "__main__":
    main()
