"""Simulate the two-edge schedule and reject a compiled alignment defect."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent.parent
# Separate, literal pre-edge input and post-edge output columns.
# Ready, Valid, X, Y, SelectSlow, OutputValid, Result
EDGES = [
    (1, 1, 31, 2, 0, 0, 0), (0, 1, 31, 2, 0, 0, 0),
    (1, 1, 7, 2, 1, 1, 1),  (0, 1, 7, 2, 1, 0, 0),
    (1, 0, 0, 0, 0, 1, 10), (0, 0, 0, 0, 0, 0, 0),
    (1, 1, 19, 24, 1, 0, 0), (0, 1, 19, 24, 1, 0, 0),
    (1, 1, 15, 20, 0, 1, 22), (0, 1, 15, 20, 0, 0, 0),
    (1, 0, 0, 0, 0, 1, 3),
]


def scenario(reset_during_issue):
    steps = []
    output = {"OutputValid": 0, "Result": 0}
    rows = [(0, 0, 0, 0, 0, 0, 0)] * 3 + EDGES
    for i, (ready, valid, x, y, slow, out_valid, result) in enumerate(rows):
        edge = i - 3
        ns = 5 + 10 * i
        reset = i == 0 or (reset_during_issue and edge == 2)
        if reset_during_issue and 2 <= edge <= 7:
            # Request at edge 2 flushes the old word. Release uses edges 3 and 4.
            # Edge 5 is the first open slot, with Valid low. Edge 7 issues (19,24).
            ready = int(edge in (5, 7))
            out_valid, result = 0, 0
        if reset_during_issue and edge == 8:
            ready, out_valid, result = 0, 0, 0
        if reset_during_issue and edge == 9:
            ready, out_valid, result = 1, 1, 22
        if reset_during_issue and edge == 10:
            ready, out_valid, result = 0, 0, 0
        steps.append({"time": (ns - 1) * 1_000_000,
                      "set": {"Clock": 0, "Request": int(reset), "Valid": valid,
                              "X": x, "Y": y, "SelectSlow": slow}})
        settled = {"OutputValid": out_valid, "Result": result}
        steps.append({"time": ns * 1_000_000, "set": {"Clock": 1},
                      "before": {"Ready": ready, **output}, "expect": settled})
        output = settled
    return {"inputs": {"Request": 1}, "steps": steps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dotnet", default="dotnet")
    args = parser.parse_args()
    practice = EXAMPLES / ("praxis-listings" if EXAMPLES.name == "beispiele" else "practical-listings")
    runner = practice / "Runner/bin/Debug/net10.0/Runner.dll"
    source = (HERE / "Scheduled.cs").relative_to(EXAMPLES).as_posix()
    job = {"model": "Book.Schedules.Scheduled", "sources": [source, "csharp-hdl/Widths.cs"],
           "cases": [scenario(False), scenario(True)]}
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "job.json"
        for defect in (False, True):
            if defect:
                # A current selector chooses the next word's operation one stage too early.
                job["replacements"] = {source: {"Hw.Mux(Hw.Q(S1),": "Hw.Mux(Hw.Q(S0),"}}
            path.write_text(json.dumps(job))
            proc = subprocess.run([args.dotnet, str(runner), str(EXAMPLES), str(path)],
                                  text=True, capture_output=True)
            if proc.returncode != (2 if defect else 0):
                raise SystemExit(proc.stderr or proc.stdout)
            report = json.loads(proc.stdout)
            if defect:
                failure = report["diagnostic"]
                expected = ("Result", "Settled", "125000000", 22, 11)
                actual = tuple(failure[k] for k in ("port", "phase", "time", "expected", "actual"))
                if not report["compiled"] or actual != expected:
                    raise SystemExit(f"Unexpected defect signature: {actual}")
                print("Selector defect detected at 125 ns:", actual)
            else:
                print("Both schedules passed:", report["result"]["checks"], "observations")


if __name__ == "__main__":
    main()
