"""EX-216. Check all trial fronts by enumerating the attainable cost budgets."""
from pareto import frontier
from trial_grid import run


def budgets(rows):
    if not rows:
        return set()
    selected = set()
    for limit in sorted({cost for _, cost, _ in rows}):
        possible = [(time, cost, tag) for tag, cost, time in rows if cost <= limit]
        best = min((time, cost) for time, cost, _ in possible)
        selected.update(tag for time, cost, tag in possible if (time, cost) == best)
    return selected


def audit(report):
    for metric in ("median", "mean", "worst"):
        pool = [(tag, r["cost"], r[metric+"Ps"]) for tag, r in report["rows"].items()]
        ids = budgets(pool)
        if ids != set(report[metric]["front"]) or ids != {x[0] for x in frontier(pool)}:
            raise ValueError(f"{metric}: budgets and pairwise dominance disagree")
    return sorted(t for t, r in report["rows"].items() if max(r["timesPs"]) <= 2_600_000)


def limit(period):
    """What if the third P4R8 period were different? Return winner on worst time."""
    if type(period) is not int or period <= 0:
        raise ValueError("positive period required")
    times = (max(3800, 3900, 4000)*638, max(3400, 3500, period)*637)
    return "P2R4" if times[0] <= times[1] else "P4R8"


if __name__ == "__main__":
    for result in (run(), run(missing=[("P4R8", 3)], failed=[("D1R2", 1)])):
        print(len(result["rows"]), "complete,", "meet deadline", audit(result))
        for key in ("median", "mean", "worst"):
            print(key, result[key])
    for t in (4006, 4007, 4081, 4082):
        print(t, "ps", limit(t), 637*t)
