"""Recompute the published decision, or collect fresh implementation results."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from dse_core import CODES, latency, source, vectors
from dse_rank import MHZ, SEEDS, rank
from hdl import replay
from lab_route import measure
from tools import Tools

HERE = Path(__file__).resolve().parent
PROJECTS = HERE.parent / "schaltungen"


def inputs(code):
    project = PROJECTS / ("Trial" + code)
    path = project / (project.name + ".cs")
    rows = vectors(code)
    with gzip.open(project / "cases.json.gz") as file:
        if path.read_text(encoding="utf-8") != source(code) or json.load(file) != rows:
            raise ValueError(f"{code}: generated circuit or test vectors differ")
    return project, rows, dict(
        source=sha256(path.read_bytes()).hexdigest(),
        widths=sha256((project / "Widths.cs").read_bytes()).hexdigest(),
        trace=sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        samples=len(rows))


def recorded():
    report = json.loads((HERE / "exploration.json").read_bytes())
    for code in CODES:
        _, _, fields = inputs(code)
        for key, value in fields.items():
            if report["variants"][code]["checks"][key] != value:
                raise ValueError((code, key))
    decision = rank(report["variants"])
    if decision != report["decision"]:
        raise ValueError("ranking differs from the original sweep")
    return decision


def trial(code, directory, suite):
    project, rows, checks = inputs(code)
    work = directory / project.name
    export = work / "export"
    tools = Tools(suite, work / "eda")
    subprocess.run(["dotnet", "run", "--project", project.name + ".csproj",
                    "--", "--export", export], cwd=project, check=True)
    metadata = json.loads((export / "export.json").read_bytes())
    checks["model"] = metadata["identity"]["modelHash"]
    checks["replay"] = replay(tools, export, [{"values": row} for row in rows],
                              project.name.lower())
    timing = measure(export, tools, project.name, mhz=MHZ, seeds=SEEDS)
    return dict(latency=latency(code), checks=checks, timing=timing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, help="OSS CAD Suite root containing bin/")
    parser.add_argument("--out", type=Path, help="new directory for all eight runs")
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 9))
    args = parser.parse_args()
    if bool(args.out) != bool(args.suite):
        parser.error("use --suite and --out together")
    if args.out:
        out = args.out.resolve()
        out.mkdir(parents=True)
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            jobs = {code: pool.submit(trial, code, out, args.suite) for code in CODES}
            variants = {code: job.result() for code, job in jobs.items()}
        decision = rank(variants)
        data = dict(variants=variants, decision=decision)
        (out / "exploration.json").write_text(json.dumps(data, indent=2) + "\n")
    else:
        decision = recorded()
    for code, row in decision["rows"].items():
        print(code, "FF", row["coreFF"], "LUT4", row["coreLUT4"], "slack (ps)", row["slackPs"])
    print("Pareto:", *decision["front"])


if __name__ == "__main__":
    main()
