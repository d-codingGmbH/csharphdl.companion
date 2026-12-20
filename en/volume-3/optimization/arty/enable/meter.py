"""A7E1 only. Compare useful bytes, including independent repeat and controls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from arty.monitor import receive as uart
from arty.monitor.evaluate import sample

MARKER = b"A7E1"
LANES = 256
HZ = 100_000_000


def summarize(values):
    return dict(mean=mean(values), sd=stdev(values), low=min(values), high=max(values))


def series(raw):
    rows = uart.decode(raw, marker=MARKER)
    physical = [sample(r) for r in rows]
    metrics = {k: summarize([s[k] for s in physical]) for k in ("V", "mA", "degC")}
    by_trial = {}
    for p, r in enumerate(rows):
        if r["profile"] == 0:
            continue
        if rows[p-1]["profile"] or rows[p+1]["profile"]:
            raise ValueError("missing idle neighbours")
        delta = physical[p]["mW"] - (physical[p-1]["mW"] + physical[p+1]["mW"])/2
        trial = by_trial.setdefault(r["index"]//15, {})
        trial[r["mode"], r["profile"]] = (delta, r["transfers"]*LANES)
    result = dict(sha256=sha256(raw).hexdigest(), frames=len(rows), ranges=metrics,
                  first=rows[0]["index"], last=rows[-1]["index"],
                  adcCounts={c: sorted({r["n"+c] for r in rows}) for c in "IVT"})
    for key, profile in (("burst", 1), ("busy", 2)):
        sham, free, gated, diffs, rates = [], [], [], [], set()
        for trial in by_trial.values():
            control, quiet = trial[0, profile]
            a, count = trial[1, profile]
            b, other = trial[2, profile]
            if quiet or count <= 0 or count != other:
                raise ValueError("unequal useful work")
            rates.add(count*HZ/uart.CYCLES)
            sham.append(control)
            free.append(a)
            gated.append(b)
            diffs.append(a-b)
        if len(rates) != 1:
            raise ValueError("rate changed")
        result[key] = dict(usefulBytesPerSecond=rates.pop(), trials=len(diffs),
                           sham_mW=summarize(sham), free_mW=summarize(free),
                           gated_mW=summarize(gated), diff_mW=summarize(diffs),
                           blocks_mW=[mean(diffs[i:i+12]) for i in range(0, len(diffs), 12)])
    return result


def compare(first, second):
    a, b = series(first), series(second)
    if a["last"] >= b["first"]:
        raise ValueError("require two disjoint captures in order without restart or wrap")
    if min(a["frames"], b["frames"]) < 2*uart.SERIES:
        raise ValueError("two complete blocks per capture required")
    # Two differences from a common baseline, hence twice the one-window floor.
    def peak(s):
        return max(abs(s["high"]), abs(s["low"]))
    floor = max(2*2000/4096*c["ranges"]["V"]["high"] for c in (a, b))
    sham = 2*max(peak(c[p]["sham_mW"]) for p in ("burst", "busy") for c in (a, b))
    busy = max(peak(c["busy"]["diff_mW"]) for c in (a, b))
    limit = max(floor, sham, busy)
    observed = [v for c in (a, b) for v in c["burst"]["blocks_mW"]]
    sign = 1 if min(observed) > limit else -1 if max(observed) < -limit else 0
    out = dict(first=a, second=b, twoCodes_mW=floor, doubleSham_mW=sham, fullLoad_mW=busy,
               threshold_mW=limit, direction=sign)
    if sign:
        out["difference_pJ_per_useful_byte"] = [
            c["burst"]["diff_mW"]["mean"] * 1e9 / c["burst"]["usefulBytesPerSecond"]
            for c in (a, b)]
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--port", help="POSIX serial device to read for two blocks")
    source.add_argument("--compare", nargs=2, type=Path, metavar=("FIRST", "SECOND"))
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.port:
        if not args.out or args.out.exists():
            cli.error("--port requires --out and a new filename")
        data = uart.receive(args.port, 2, 55, marker=MARKER)
        result = series(data)
        with args.out.open("xb") as f:
            f.write(data)
    else:
        if args.out:
            cli.error("use stdout with --compare")
        result = compare(*(p.read_bytes() for p in args.compare))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
