"""EX-215/216. Discrete design selection with exact rational preference weights.

The sample table is an input to a paper exercise, not FPGA measurements.
The reusable selection functions take (unique ID, cost, delay) triples.
Both objectives are minimized. All identifiers tied on both axes are kept.
"""
from fractions import Fraction


# ID, arithmetic slots, cycles per block, independent scratch memories
TABLE = (
    ("K", 1, 130, 1),
    ("A", 2, 120, 1),
    ("X", 3, 60, 3),
    ("B", 4, 110, 1),
    ("F", 4, 115, 1),
    ("C1", 6, 70, 2),
    ("C2", 6, 70, 1),
    ("G", 8, 70, 1),
    ("D", 10, 40, 2),
    ("L", 22, 30, 2),
)
SCALES = ((2, 10), (40, 120))


def checked(rows):
    result, seen = [], set()
    for name, cost, delay in rows:
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError("unique nonempty IDs required")
        if any(type(x) is not int or x < 0 for x in (cost, delay)):
            raise ValueError("nonnegative integer cost and delay required")
        result.append((name, cost, delay))
        seen.add(name)
    return result


def feasible(rows, max_cost, max_delay):
    return [r for r in checked(rows) if r[1] <= max_cost and r[2] <= max_delay]


def example(max_cost=10, max_delay=120, memories=2):
    rows = [(i, c, t) for i, c, t, m in TABLE if m <= memories]
    return feasible(rows, max_cost, max_delay)


def dominates(p, q):
    _, a, t = p
    _, b, u = q
    return a <= b and t <= u and (a < b or t < u)


def frontier(rows):
    rows = checked(rows)
    return [q for q in rows if not any(dominates(p, q) for p in rows)]


def sweep(rows):
    """Independent check by sorting. Return IDs in input order."""
    rows = checked(rows)
    best = None
    keep = set()
    for _, cost, delay in sorted(rows, key=lambda x: (x[1], x[2])):
        if best is None or delay < best:
            keep.add((cost, delay))
            best = delay
    return [row for row in rows if row[1:] in keep]


def score(row, weight, scales=SCALES):
    (lo, hi), (start, end) = scales
    if hi <= lo or end <= start or not 0 <= weight <= 1:
        raise ValueError("positive spans and a weight in [0,1] required")
    _, cost, delay = row
    a = Fraction(cost - lo, hi - lo)
    t = Fraction(delay - start, end - start)
    w = Fraction(weight)
    return w*a + (1-w)*t


def winners(rows, weight, scales=SCALES):
    """All minimizers on the frontier, including ties at weight 0 or 1."""
    values = [(r, score(r, weight, scales)) for r in frontier(rows)]
    minimum = min((value for _, value in values), default=None)
    return [r for r, value in values if value == minimum]


def interval(rows, row, scales=SCALES):
    """Closed interval of cost weights winning on the frontier, or None."""
    candidates = frontier(rows)
    if row not in candidates:
        return None
    low, high = Fraction(0), Fraction(1)
    for other in candidates:
        # Difference between two scores is intercept + slope*weight.
        intercept = score(row, 0, scales) - score(other, 0, scales)
        slope = score(row, 1, scales) - score(other, 1, scales) - intercept
        if slope > 0:
            high = min(high, -intercept / slope)
        elif slope < 0:
            low = max(low, -intercept / slope)
        elif intercept > 0:
            return None
    return (low, high) if low <= high else None


def main():
    rows = example()
    front = frontier(rows)
    if front != sweep(rows):
        raise AssertionError("frontier mismatch")
    print("eligible", rows)
    for row in front:
        print(row, "weight interval", interval(rows, row))
    for percentage in (42, 43, 50, 55, 56):
        print("cost weight (%)", percentage, winners(rows, Fraction(percentage, 100)))
    for budget in (3, 4, 6, 10):
        print("fastest, budget", budget, winners(example(max_cost=budget), 0))
    extended = example(max_cost=18) + [("R", 18, 115)]
    print("fixed anchors", winners(extended, Fraction(1, 2)))
    print("changed anchors", winners(extended, Fraction(1, 2), ((2, 18), (40, 120))))


if __name__ == "__main__":
    main()
