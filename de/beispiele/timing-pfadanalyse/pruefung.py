#!/usr/bin/env python3
"""Check fictional ps budgets; this is not static timing analysis of a circuit."""
import json
from pathlib import Path


# Hand-calculated expected arrival, required time, and slack in ps.
EXPECTED = {
    "A": (10000, 9800, -200, 800, 450, 350),
    "B": (8800, 9800, 1000, 650, 450, 200),
    "C": (7200, 7400, 200, 300, 0, 300),
    "D": (7200, 8050, 850, 300, 650, -350),
    "E": (7600, 8050, 450, 680, 650, 30),
}


def evaluate(c):
    assert c["period"] > 0
    assert 0 <= c["cq_min"] <= c["cq_max"]
    assert 0 <= c["data_min"] <= c["data_max"]
    assert all(c[k] >= 0 for k in ("setup", "hold", "u_setup", "u_hold"))
    setup_arrival = c["cq_max"] + c["data_max"]
    setup_required = c["period"] + c["skew"] - c["setup"] - c["u_setup"]
    hold_arrival = c["cq_min"] + c["data_min"]
    hold_required = c["skew"] + c["hold"] + c["u_hold"]
    return (setup_arrival, setup_required, setup_required - setup_arrival,
            hold_arrival, hold_required, hold_arrival - hold_required)


def main():
    data = json.loads((Path(__file__).parent / "faelle.json").read_text(encoding="utf-8"))
    assert data["units"] == "ps"
    cases = {c["id"]: c for c in data["cases"]}
    assert set(cases) == set(EXPECTED)
    for name, expected in EXPECTED.items():
        actual = evaluate(cases[name])
        assert actual == expected, (name, actual, expected)
        print(f"{name}: setup={actual[2]:+d} ps, hold={actual[5]:+d} ps")

    # Counterexample: pretending a larger period fixes same-edge hold.
    slower = dict(cases["D"], period=16000)
    assert evaluate(slower)[2] == 8850 and evaluate(slower)[5] == -350
    # Counterexample: reversed skew sign produces the wrong A setup and hold.
    wrong_sign = dict(cases["A"], skew=-cases["A"]["skew"])
    assert evaluate(wrong_sign)[2] == -600 and evaluate(wrong_sign)[5] == 750
    assert evaluate(wrong_sign) != EXPECTED["A"]
    # 1000 ps = 1 ns: multiplying by ten is not a valid conversion.
    assert cases["A"]["cq_max"] / 1000 == 1
    assert cases["A"]["cq_max"] / 10 != 1
    print("Counterexamples detected: period-only hold fix, reversed skew, unit error")


if __name__ == "__main__":
    main()
