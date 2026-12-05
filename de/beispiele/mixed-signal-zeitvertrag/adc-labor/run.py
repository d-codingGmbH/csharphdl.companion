"""Compare a sampled ADC input with a loaded electrical circuit."""
import argparse
import csv
from bisect import bisect_left
from decimal import Decimal
from math import exp
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FS_PER_NS = 1_000_000
FS_PER_S = 10**15
UV_PER_V = 10**6
EPOCH_FS = 9_007_199_247_240_999
SETTINGS = {
    "coarse": ("0.1n", "reltol=1e-8 abstol=1e-12 vntol=1e-9", 40),
    "fine": ("0.05n", "reltol=1e-10 abstol=1e-14 vntol=1e-11", 15),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def invoke(command, work):
    result = subprocess.run(command, cwd=work, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    require(result.returncode == 0, f"{command[0]} failed:\n{result.stdout}")
    return result.stdout


def ideal_step_uv(sample_ns):
    """Exact response between drive changes, evaluated with binary64 exp."""
    voltage = target = -190_000
    start = 0
    for edge, next_target in [(12, 950_000), (34, -190_000),
                              (50, 950_000), (63, -190_000)]:
        if edge > sample_ns:
            break
        voltage = target + (voltage - target) * exp(-(edge - start) / 9.5)
        start, target = edge, next_target
    return target + (voltage - target) * exp(-(sample_ns - start) / 9.5)


def interpolate(times_s, volts, sample_ns):
    t = Decimal(sample_ns) / 10**9
    right = bisect_left(times_s, t)
    if right < len(times_s) and times_s[right] == t:
        return right, right, volts[right] * UV_PER_V
    require(0 < right < len(times_s), f"no bracket at {sample_ns} ns")
    left = right - 1
    fraction = (t - times_s[left]) / (times_s[right] - times_s[left])
    uv = UV_PER_V * (volts[left] + fraction * (volts[right] - volts[left]))
    return left, right, uv


def run_solver(name, rows, step_samples, args, work):
    work.mkdir()
    step, tolerances, ramp_limit = SETTINGS[name]
    template = (HERE / "loaded-rc.cir").read_text()
    deck = template.replace("@STEP@", step).replace("@TOL@", tolerances)
    (work / "rc.cir").write_text(deck)
    (work / "ngspice.log").write_text(invoke([args.ngspice, "-b", "rc.cir"], work))
    raw = (work / "voltage.dat").read_text().splitlines()
    times, volts = zip(*(tuple(map(Decimal, line.split())) for line in raw if line.strip()))
    require(all(b > a for a, b in zip(times, times[1:])), "unordered SPICE times")
    require(abs(times[-1] * FS_PER_S - 80 * FS_PER_NS) <= Decimal("0.001"),
            "electrical run did not end at 80 ns")
    inputs, deltas, ramp_errors = [], [], []
    with (work / "acquisitions.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["sample_ns", "left_s", "left_v", "right_s", "right_v",
                         "interpolated_uv", "step_uv", "model_delta_uv", "ramp_error_uv"])
        for row, ideal in zip(rows, step_samples):
            ns = int(row["sample_ns"])
            left, right, uv = interpolate(times, volts, ns)
            delta = abs(uv - ideal)
            ramp_error = abs(uv - Decimal(row["ramp_uv"]))
            require(delta <= 7000, f"{name}, {ns} ns: model delta {delta:.3f} uV > 7000 uV")
            require(ramp_error <= ramp_limit, f"{name}, {ns} ns: ramp error {ramp_error:.3f} uV")
            writer.writerow([ns, times[left], volts[left], times[right], volts[right],
                             uv, ideal, delta, ramp_error])
            inputs.append(round(uv))
            deltas.append(delta)
            ramp_errors.append(ramp_error)
    at = rows[deltas.index(max(deltas))]["sample_ns"]
    print(f"{name}: max model delta {max(deltas):.3f} uV at {at} ns; "
          f"max ramp error {max(ramp_errors):.3f} uV", flush=True)
    return inputs


def digital_run(name, rows, inputs, args, work, binary):
    (work / "input-uv.txt").write_text("".join(f"{uv}\n" for uv in inputs))
    command = [args.vvp, str(binary)]
    if args.shift_first and name == "coarse":
        command.append("+EARLY")
    output = invoke(command, work)
    (work / "edges.log").write_text(output)
    edges = [line.split()[1:] for line in output.splitlines() if line.startswith("EDGE ")]
    require(len(edges) == len(rows) + 1, f"{name}: incomplete digital trace")
    for slot, edge in enumerate(edges, 1):
        require(int(edge[0]) == slot, f"{name}: out-of-order digital trace")
    for i, row in enumerate(rows):
        for index, signal, field, column in [(i, "SENSE", "sample_ns", 2),
                                              (i + 1, "CONTROL", "settled_ns", 3)]:
            edge = edges[index]
            expected = EPOCH_FS + FS_PER_NS * int(row[field])
            actual = EPOCH_FS + int(edge[1])
            require(expected == actual,
                    f"{name} {signal}[{i}]: expected {expected} fs, got {actual} fs "
                    f"(delta {actual - expected} fs, bit {edge[column]}, expected {row['sense']})")
            require(edge[column] == row["sense"],
                    f"{name} {signal}[{i}] at {actual} fs: got {edge[column]}, expected {row['sense']}")
    print(f"{name}: SENSE={''.join(e[2] for e in edges[:-1])}, "
          f"CONTROL={''.join(e[3] for e in edges[1:])}, exact digital times", flush=True)


def experiment(args, directory):
    with (HERE / "reference.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 7, "expected seven acquisitions")
    ideal = [Decimal(str(ideal_step_uv(int(row["sample_ns"])))) for row in rows]
    inputs = [round(uv) for uv in ideal]
    for row, uv, integer_uv in zip(rows, ideal, inputs):
        require(abs(uv - Decimal(row["step_uv"])) < Decimal("0.001"), "ideal RC reference")
        magnitude = abs(integer_uv) // 4096
        raw_code = -magnitude if integer_uv < 0 else magnitude
        code = min(255, max(0, raw_code))
        require(code == int(row["adc8"]), f"ADC mismatch at {row['sample_ns']} ns")

    binary = directory / "controller.vvp"
    compiler = [args.iverilog]
    if args.ivl_dir:
        compiler.extend(["-B", args.ivl_dir])
    invoke(compiler + ["-g2012", "-s", "bench", "-o", str(binary),
                       str(HERE / "controller.sv")], directory)
    sampled = directory / "sampled"
    sampled.mkdir()
    digital_run("sampled", rows, inputs, args, sampled, binary)
    for name in SETTINGS:
        work = directory / name
        inputs = run_solver(name, rows, ideal, args, work)
        digital_run(name, rows, inputs, args, work, binary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--iverilog", default="iverilog")
    parser.add_argument("--vvp", default="vvp")
    parser.add_argument("--ivl-dir", help="Icarus compiler support directory (relocated installation)")
    parser.add_argument("--output", type=Path, help="retain traces in a new directory")
    parser.add_argument("--shift-first", action="store_true",
                        help="move the first coarse digital edge 1 fs earlier")
    args = parser.parse_args()
    if args.output:
        directory = args.output.resolve()
        directory.mkdir()
        experiment(args, directory)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            experiment(args, Path(tmp))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"FAIL: {error}")
