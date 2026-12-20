"""Window averages for the Arty. No simultaneous V/I sampling is implied."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, stdev

if __package__:
    from .receive import decode, SERIES
else:
    from receive import decode, SERIES


def sample(record):
    i, v, t = (record["sum" + k] / record["n" + k] / 4096 for k in "IVT")
    if min(i, v, t) <= 0 or max(i, v, t) >= 4095 / 4096:
        raise ValueError("invalid or clipped channel mean")
    return dict(mA=2000 * i, V=3 * v, degC=503.975 * t - 273.15, mW=6000 * i * v)


def summary(xs):
    return dict(mean=mean(xs), sd=stdev(xs), low=min(xs), high=max(xs))


def compare(rows, mode, profile):
    # Every active measurement is bracketed by idle windows of the same length.
    selected = [k for k, row in enumerate(rows)
                if row["mode"] == mode and row["profile"] == profile]
    deltas, baselines, currents, rates = [], [], [], []
    for k in selected:
        row = rows[k]
        triple = [sample(r) for r in rows[k-1:k+2]]
        a, b, c = triple
        ref = (a["mW"] + c["mW"]) / 2
        deltas.append(b["mW"] - ref)
        baselines.append(ref)
        currents.append(b["mA"] - (a["mA"] + c["mA"]) / 2)
        rates.append(row["transfers"] * (256 if mode == 2 else 1) / 0.064)
    if len(set(rates)) != 1:
        raise ValueError("nonuniform workload")
    group = [mean(deltas[i:i+12]) for i in range(0, len(deltas), 12)]
    return dict(pairs=len(deltas), firstIndex=rows[selected[0]]["index"],
                baseline_mW=summary(baselines), delta_mW=summary(deltas),
                delta_mA=summary(currents), blockMeans_mW=group,
                bytesPerSecond=rates[0])


def evaluate(raw):
    rows = decode(raw)
    samples = [sample(r) for r in rows]
    report = dict(sha256=sha256(raw).hexdigest(), frames=len(rows), series=len(rows) // SERIES,
                  first=rows[0]["index"], last=rows[-1]["index"],
                  ranges={k: summary([s[k] for s in samples]) for k in ("V", "mA", "degC")},
                  counts={k: sorted(set(r["n" + k] for r in rows)) for k in "IVT"})
    # Conservative screening rule for this experiment, not an instrument rating
    # or a confidence interval. Require every block mean to exceed both the
    # largest absolute sham difference and a full nominal current code at Vmax.
    for profile, key in ((1, "burst"), (2, "busy")):
        data = {label: compare(rows, mode, profile)
                for mode, label in enumerate(("control", "single", "bank"))}
        sham = data["control"]["delta_mW"]
        limit = max(abs(sham["low"]), abs(sham["high"]),
                    2000 / 4096 * report["ranges"]["V"]["high"])
        data["screen_mW"] = limit
        for label in ("single", "bank"):
            entry = data[label]
            passes = len(entry["blockMeans_mW"]) >= 2 and min(entry["blockMeans_mW"]) > limit
            entry["aboveScreen"] = passes
            if passes:
                entry["increment_pJ_per_byte"] = (entry["delta_mW"]["mean"] * 1e9 /
                                                   entry["bytesPerSecond"])
        report[key] = data
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.input.read_bytes()), indent=2, allow_nan=False))
