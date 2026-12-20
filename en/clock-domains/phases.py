"""Verify the stored SDK results and RTL traces with a discrete edge calculation."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ("cpu", "dma", "ping")


def same(actual, expected, case):
    if actual != expected:
        raise ValueError(f"{case}: observed {actual}, expected {expected}")


def edge_after(time, period, phase):
    for delay in range(1, period + 1):
        if (time + delay - phase) % period == 0:
            return time + delay
    raise ValueError(period)


def blocks(mode, phase):
    """Advance through three blocks. All values are nanoseconds."""
    start = 0
    for _ in range(3):
        ready = start + 102580
        request = ready + (0 if mode == "cpu" else 2970)
        dispatch = edge_after(request, 40, phase) + 80
        notice = dispatch + (1449 if mode == "cpu" else 153) * 40
        free = edge_after(notice, 10, 0) + 20
        yield ready, request, dispatch, notice, free
        start = (ready if mode == "ping" else free) + 10


def table(base, name):
    with (base / (name + ".csv")).open(newline="", encoding="utf-8") as file:
        rows = csv.reader(file)
        next(rows)
        result = {}
        for mode, phase, number, *tail in rows:
            key = mode, int(phase), int(number)
            if key in result:
                raise ValueError(f"Duplicate {key}")
            result[key] = tail if name == "faults" else tuple(map(int, tail))
    return result


def compare(base=HERE):
    baseline = table(base, "prediction")
    traces = table(base, "rtl")
    faults = table(base, "faults")
    summary = {}
    for mode in MODES:
        duration, ends, flight = [], [], []
        for phase in range(40):
            for i, t in enumerate(blocks(mode, phase), 1):
                key = mode, phase, i
                ready, request, dispatch, notice, free = t
                same(traces.pop(key), t, key)
                latency = notice - ready
                same(baseline.pop(key), (ready, request, notice, latency,
                                          int(latency <= 15000)), key)
                duration.append(latency)
                flight.append(dispatch - request)
                if i == 3:
                    ends.append(notice)
            if mode != "cpu":
                same(faults.pop((mode, phase, 1)), ["DMA", "71", "0", "0", "0"],
                     (mode, phase, "copy fault"))
            same(faults.pop((mode, phase, 2)),
                 ["CPU", "0" if mode == "cpu" else "144", "1", "0", "0"],
                 (mode, phase, "report fault"))
        same(set(flight), set(range(81, 121)), mode)
        summary[mode] = (min(duration), max(duration), min(ends), max(ends),
                         sum(t <= 15000 for t in duration))
    same((baseline, traces, faults), ({}, {}, {}), "extra rows")
    return summary


def verify_archives(directory, base=HERE):
    rows = (base / "Transfer" / "archives.sha256").read_text().splitlines()
    expected = {f"{m}-{i:02}" for m in MODES for i in range(40)}
    same({p.stem for p in directory.glob("*.json")}, expected, "files")
    for row in rows:
        key, digest = row.split()
        expected.remove(key)
        data = (directory / (key + ".json")).read_bytes()
        same(sha256(data).hexdigest(), digest, key)
        w = json.loads(data)["workload"]
        same(w["name"], key, key)
        mode, phase = key.split("-")
        same([o["earliestEdge"] * 10 for o in w["offers"]],
             [i[0] for i in blocks(mode, int(phase))], key)
    same(expected, set(), "missing archives")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    args = parser.parse_args()
    if args.archives:
        verify_archives(args.archives)
    print("mode    min_ns max_ns third_min_ns third_max_ns met_of_120")
    for name, result in compare().items():
        print(f"{name:6s}", *result)
    print("PASS 360 + 200")
