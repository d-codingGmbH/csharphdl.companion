"""Reproducible teaching scenario. All periods are assumptions, not measurements.

A seed is a column in a fixed table. The workload covers 64 corrected
samples with a minimum spacing of ten clocks, including pipeline drain.
All costs are model points and all elapsed times are integer picoseconds.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from re import fullmatch


SEEDS = (1, 2, 3)


def periods(name):
    """Assume one slow outlier for P4R8. No random generator is involved."""
    if name == "P4R8":
        return (3400, 3500, 4500)
    if name == "P2R4":
        return (3800, 3900, 4000)
    return (3900, 4000, 4100)


def digest(fields):
    data = json.dumps(fields, separators=(",", ":"), ensure_ascii=True)
    return sha256(data.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Job:
    name: str
    cost: int
    cycles: int
    periods_ps: tuple[int, int, int]
    seed: int
    workload_hash: str

    def __post_init__(self):
        if (not isinstance(self.name, str) or not self.name.isascii()
                or not self.name.isprintable() or not self.name
                or " " in self.name):
            raise ValueError("invalid candidate ID")
        if not isinstance(self.workload_hash, str) or not fullmatch(
                r"[a-f0-9]{64}", self.workload_hash):
            raise ValueError("invalid workload hash")
        if (type(self.seed) is not int or self.seed not in SEEDS
                or type(self.periods_ps) is not tuple or len(self.periods_ps) != 3
                or any(type(v) is not int or v <= 0
                       for v in (self.cost, self.cycles, *self.periods_ps))):
            raise ValueError("invalid job parameters")

    @property
    def input_hash(self):
        # Identify the whole scenario for this candidate, independently of
        # scheduling order or the presence of unrelated candidates.
        return digest(("grid-v1", self.workload_hash, self.name, self.cost, self.cycles,
                       self.periods_ps))

    @property
    def job_id(self):
        return digest((self.input_hash, self.seed))

    @property
    def period_ps(self):
        return self.periods_ps[self.seed - 1]


@dataclass(frozen=True)
class Result:
    job_id: str
    time_ps: int | None  # None marks a failed run. Missing runs have no row.


def jobs(candidates):
    from design_space import TAPS, workload
    data = digest((10, TAPS, workload()))
    plan = tuple(Job(name, cost, cycles, periods(name), seed, data)
                 for name, cost, cycles in candidates for seed in SEEDS)
    _index(plan)
    return tuple(sorted(plan, key=lambda j: (j.name, j.seed)))


def _index(plan):
    index, hashes = {}, {}
    for job in plan:
        if hashes.setdefault(job.name, job.input_hash) != job.input_hash:
            raise ValueError("inconsistent inputs for one candidate")
        key = (job.name, job.seed)
        if key in index:
            raise ValueError("duplicate job")
        index[key] = job
    if len({j.workload_hash for j in index.values()}) > 1:
        raise ValueError("mixed workloads")
    if not index or len(index) != len(SEEDS) * len(hashes):
        raise ValueError("expected three planned seeds per candidate")
    return index


def simulate(plan, *, missing=(), failed=()):
    """Omit or fail selected (name, seed) pairs for a controlled experiment."""
    index = _index(plan)
    missing, failed = set(missing), set(failed)
    if missing & failed or (missing | failed) - index.keys():
        raise ValueError("conflicting or unknown run selection")
    return tuple(Result(j.job_id, None if key in failed else j.cycles * j.period_ps)
                 for key, j in index.items() if key not in missing)


def selection(rows, metric):
    """Minimize time and cost. Keep distinct candidates tied on both axes."""
    def dominates(a, b):
        return (a["cost"] <= b["cost"] and a[metric] <= b[metric]
                and (a["cost"] < b["cost"] or a[metric] < b[metric]))

    front = [name for name, row in rows.items()
             if not any(dominates(other, row) for other in rows.values())]
    front.sort(key=lambda name: (rows[name]["cost"], name))
    # Tie-break equal times by lower cost, then lexical ID.
    winner = min(front, key=lambda n: (rows[n][metric], rows[n]["cost"], n),
                 default=None)
    return dict(front=front, winner=winner)


def summarize(plan, results):
    """Join by full digest. Only compare complete, successful triples."""
    index = _index(plan)
    expected = {j.job_id: key for key, j in index.items()}
    times = {}
    for result in results:
        if result.job_id not in expected:
            raise ValueError("unknown or stale job ID")
        key = expected[result.job_id]
        if key in times:
            raise ValueError("duplicate result")
        j = index[key]
        t = result.time_ps
        if t is not None and (type(t) is not int or t != j.cycles * j.period_ps):
            raise ValueError("inconsistent model time")
        times[key] = t

    missing = sorted(index.keys() - times.keys())
    failed = sorted(key for key, t in times.items() if t is None)
    excluded = {name for name, _ in missing + failed}
    rows = {}
    for name in sorted({n for n, _ in index} - excluded):
        j = index[name, 1]
        values = [times[name, seed] for seed in SEEDS]
        # All three assumed triples have an exact integer mean.
        mean, remainder = divmod(sum(values), len(SEEDS))
        if remainder:
            raise ValueError("scenario requires an integral mean in ps")
        rows[name] = dict(cost=j.cost, cycles=j.cycles, periodsPs=list(j.periods_ps),
                          timesPs=values, medianPs=sorted(values)[1],
                          worstPs=max(values), meanPs=mean)
    return dict(planned=len(index), missing=missing, failed=failed, rows=rows,
                median=selection(rows, "medianPs"), worst=selection(rows, "worstPs"),
                mean=selection(rows, "meanPs"))


def run(*, missing=(), failed=()):
    from design_space import candidates
    plan = jobs(candidates())
    return summarize(plan, simulate(plan, missing=missing, failed=failed))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
