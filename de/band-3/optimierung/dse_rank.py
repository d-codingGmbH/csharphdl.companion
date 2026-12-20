"""EX-220. Validate the eight butterfly trials and rank the eligible designs.

Input is the variants mapping with edge_lab.simulate and lab_route.measure
records. A documented timing miss excludes a design. Missing or contradictory
evidence invalidates the comparison. The caller checks source and trace hashes
against the generated inputs. All output lists use cut order, never run order.
"""
from decimal import Decimal
import re


CODES = ("O", "P", "R", "S", "PR", "PS", "RS", "PRS")
TARGET = "ECP5 45k CABGA381 speed 6 OOC"
MHZ = 70
SEEDS = (1, 2, 3)
SAMPLES = 2 * (388 + 12 + 4 + 2)  # two observations per clock
LAUNCH = 6*16 + 2
CAPTURE = 4*16 + 1
CELLS = {"coreFF": "TRELLIS_FF", "coreLUT4": "LUT4",
         "coreDSP": "MULT18X18D", "coreBRAM": "DP16KD"}


def require(ok, field):
    if not ok:
        raise ValueError(field)


def count(value, field, minimum=0):
    require(type(value) is int and value >= minimum, field)
    return value


def digest(value, field):
    require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value), field)


def milli(value, field):
    """The exported ns and MHz fields carry at most three decimal places."""
    require(type(value) in (float, int), field)
    precise = Decimal(str(value))
    require(precise.is_finite(), field)
    scaled = precise * 1000
    require(scaled == scaled.to_integral_value(), field)
    return int(scaled)


def simulation(checks):
    # simulate returns a record only after every native frame matches.
    for field in ("source", "widths", "model", "trace"):
        digest(checks[field], field)
    samples = count(checks["samples"], "samples")
    require(samples == SAMPLES, "native sample count")
    replay = checks["replay"]
    require(isinstance(replay, list), "replay")
    seen = set()
    for entry in replay:
        language = entry["language"]
        require(isinstance(language, str) and language and language not in seen,
                "duplicate or invalid replay language")
        seen.add(language)
        require(count(entry["frames"], "frames") == samples, "replay frames")
        require(count(entry["bits"], "bits") == CAPTURE*samples, "replay bits")
    require({"vhdl", "verilog"} <= seen, "missing HDL replay")


def synthesis(timing):
    require(timing["target"] == TARGET and timing["targetMHz"] == MHZ, "target")
    digest(timing["wrapper"], "wrapper")
    require(isinstance(timing["rtl"], list) and timing["rtl"], "RTL files")
    for value in timing["rtl"]:
        digest(value, "RTL file")
    cells = timing["cells"]
    require(isinstance(cells, dict) and cells, "cells")
    for name, value in cells.items():
        require(isinstance(name, str) and name, "cell type")
        count(value, name)
    for field, cell in CELLS.items():
        require(count(timing[field], field) == cells.get(cell, 0), field)
    require(timing["coreFF"] >= CAPTURE, "registered outputs")
    require(count(timing["launchBits"], "launchBits") == LAUNCH, "input width")
    require(count(timing["captureBits"], "captureBits") == CAPTURE, "output width")
    launched = count(timing["launchFF"], "launchFF", 1)
    captured = count(timing["captureFF"], "captureFF", 1)
    require(launched <= LAUNCH and captured == CAPTURE, "boundary registers")
    # Core mapping and harness mapping are independent synthesis runs.
    count(timing["benchFF"], "benchFF", launched + captured)


def route(record):
    seed = count(record["seed"], "seed")
    require(seed in SEEDS, "unexpected seed")
    delay = milli(record["criticalNs"], "criticalNs")
    wires = milli(record["routingNs"], "routingNs")
    freq = milli(record["fmaxMHz"], "fmaxMHz")
    slack = milli(record["slackNs"], "slackNs")
    require(0 < wires <= delay and freq > 0, "path or frequency")
    # Allow lab_route's 1 ps tolerance plus half a unit in each rounded field.
    require(1e9/(freq + 0.5) - 1.5 <= delay <= 1e9/(freq - 0.5) + 1.5,
            "frequency disagrees with critical path")
    require(abs((delay + slack)*MHZ - 1_000_000) <= MHZ, "slack")
    met = record["met"]
    require(type(met) is bool, "met")
    # A sub-ps miss can be printed as -0.000 ns. Keep the unrounded decision.
    require((slack >= 0 if met else slack <= 0) and
            ((2*delay-1)*MHZ <= 2_000_000 if met else (2*delay+1)*MHZ > 2_000_000),
            "timing decision")
    for field in ("start", "end", "endPort"):
        require(isinstance(record[field], str) and record[field].strip(), field)
    return seed, delay, slack, met


def summarize(code, variant):
    latency = count(variant["latency"], "latency")
    require(latency == (1 if code == "O" else 1 + len(code)), "cut latency")
    simulation(variant["checks"])
    timing = variant["timing"]
    synthesis(timing)
    require(isinstance(timing["routes"], list), "routes")
    routes = sorted(route(record) for record in timing["routes"])
    require(tuple(r[0] for r in routes) == SEEDS, "missing or repeated seed")
    worst = max(r[1] for r in routes)
    return dict(coreFF=timing["coreFF"], coreLUT4=timing["coreLUT4"],
                coreDSP=timing["coreDSP"], latency=latency, worstPs=worst,
                slackPs=min(r[2] for r in routes),
                worstSeeds=[s for s, d, _, _ in routes if d == worst],
                failedSeeds=[s for s, _, _, met in routes if not met])


def dominates(a, b):
    fields = ("coreFF", "worstPs", "latency")
    return (all(a[k] <= b[k] for k in fields) and
            any(a[k] < b[k] for k in fields))


def select(rows, limit):
    eligible = [name for name, row in rows.items()
                if not row["failedSeeds"] and row["latency"] <= limit]
    by = {q: [p for p in eligible if dominates(rows[p], rows[q])] for q in eligible}
    front = [name for name in eligible if not by[name]]

    def best(field):
        value = min((rows[name][field] for name in front), default=None)
        return [name for name in front if rows[name][field] == value]

    return dict(eligible=eligible, front=front,
                dominatedBy={q: witnesses for q, witnesses in by.items() if witnesses},
                winners=dict(fewestFF=best("coreFF"), mostSlack=best("worstPs")))


def rank(variants):
    """JSON-ready decision report. Raise ValueError on an incomplete sweep."""
    require(isinstance(variants, dict) and set(variants) == set(CODES), "variant IDs")
    rows, traces, widths = {}, {}, set()
    for code in CODES:
        try:
            row = rows[code] = summarize(code, variants[code])
            checks = variants[code]["checks"]
            widths.add(checks["widths"])
            old = traces.setdefault(row["latency"], checks["trace"])
            require(old == checks["trace"], "different traces at equal latency")
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"{code}: {error}") from error
    require(len(widths) == 1, "inconsistent width definitions")
    excluded = {code: row["failedSeeds"] for code, row in rows.items() if row["failedSeeds"]}
    return dict(rows=rows, excluded=excluded, **select(rows, 4),
                limits={str(limit): select(rows, limit) for limit in (2, 3)})
