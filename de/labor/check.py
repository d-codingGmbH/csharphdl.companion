"""Independent arithmetic and timing checks for the reader labs. Python 3.10+."""
from pathlib import Path
from fractions import Fraction
import json

ROOT = Path(__file__).resolve().parent


def cases(name):
    return json.loads((ROOT / name / "cases.json").read_text(encoding="utf-8"))


def require(actual, expected):
    if actual != expected:
        raise ValueError(f"{actual!r} != {expected!r}")


def schedule(memory, forwarding):
    if memory < 1:
        raise ValueError("Memory occupies at least one cycle")
    last_memory_cycle = 3 + memory
    execute = last_memory_cycle + (1 if forwarding else 2)
    return execute, execute + 2


def check_fields():
    for row in cases("Fields"):
        data, index = row["Data"], row["Offset"]
        i = 4 if set(index) - set("01") else int(index, 2)
        require(row["Selected"], data[::-1][i] if i < 4 else "X")
        require(row["Pair"], data[::-1][i:i+2][::-1] if i < 3 else "XX")
        unknown = set(data) - set("01")
        require(row["AllSet"], "0" if "0" in data else "X" if unknown else "1")
        require(row["AnySet"], "1" if "1" in data else "X" if unknown else "0")
        require(row["Odd"], "X" if unknown else str(data.count("1") % 2))
        a, b, k = (int(row[key], 2) for key in ("A", "B", "Incoming"))
        require(256 * int(row["Carry"]) + int(row["Sum"], 2), a + b + k)
        require(int(row["Diff"], 2) - 256 * int(row["Borrow"]), a - b - k)


def check_memory(name):
    rows = cases(name)
    bits = len(rows[0]["Data"])
    word = q = "X" * bits
    busy = "0"
    previous = "0"
    for r in rows:
        require(r["Index"], "01")
        rising = previous == "0" and r["Clock"] == "1"
        previous = r["Clock"]
        if name == "Reset":
            if r["Clear"] == "1":
                busy = "0"
            elif rising:
                busy = r["Run"]
            require(r["Active"], busy)
        if rising:
            if r["Reset"] == "1":
                q = "0" * bits
            else:
                if r["Store"] == "1":
                    mask = r.get("Mask", "1")
                    word = "".join(r["Data"][i] if mask[i // 8] == "1" else old
                                   for i, old in enumerate(word))
                if r["Read"] == "1":
                    q = word
        require(r["Result"], q)


def check_system():
    require(schedule(1, False), (6, 8))
    require(schedule(1, True), (5, 7))
    require(schedule(2, False), (7, 9))
    require(schedule(2, True), (6, 8))
    require(8 * 8 - 7 * 9, 1)
    require(8 * 8 - 7 * 10, -6)
    require(60 * 1000 / 60 - 60 * 1000 / 64, 62.5)
    require(4640 - 4400, 240)
    require(4640 - 4600, 40)
    require(Fraction(60000, 950), Fraction(1200, 19))
    q = 0
    for value, enable, reset, expected in [(7, 1, 0, 7), (8, 0, 0, 7),
                                            (8, 1, 0, 0), (5, 1, 1, 0)]:
        signed = value if value < 8 else value - 16
        q = 0 if reset else max(0, signed) if enable else q
        require(q, expected)


if __name__ == "__main__":
    check_fields()
    check_memory("Reset")
    check_memory("Bytes")
    check_system()
    print("PASS Fields, Reset, Bytes, Load/Add, CPU, SystemVerilog")
