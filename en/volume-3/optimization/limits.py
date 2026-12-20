"""EX-156. Reject infeasible candidates before ranking by worst time."""
from fractions import Fraction


def choose(budget):
    candidates = []
    for name, area, cycles, mhz in [("P", 580, 88, [100, 96, 110]), ("Q", 620, 80, [105, 92, 100])]:
        times = [Fraction(1000 * cycles, f) for f in mhz]
        print(name, area, "LUT,", *(f"{float(t):.2f}" for t in times), "ns")
        if area <= budget and max(times) <= 1000:
            candidates.append((max(times), name))
    return min(candidates)[1] if candidates else None


if __name__ == "__main__":
    for limit, winner in [(600, "P"), (640, "Q")]:
        if choose(limit) != winner:
            raise ValueError(limit)
        print("EX-156", limit, "LUT ->", winner)
