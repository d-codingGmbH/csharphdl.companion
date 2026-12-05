"""EX-107: check explicitly fictional assignment records, not EDA results."""
if not __debug__:
    raise RuntimeError("EX-107 requires assertions; do not use python -O")

from copy import deepcopy

JOB = {"source": "S2", "parameters": "P8", "assumptions": "A1",
       "export": "E2", "netlist": "N2", "library": "L1", "reference": "R1"}
MATCHING = {
    "export": {"source": "S2", "parameters": "P8", "assumptions": "A1", "id": "E2"},
    "binding": {"export": "E2", "netlist": "N2", "library": "L1", "bound": True},
    "functional": {"reference": "R1", "netlist": "N2", "assumptions": "A1", "status": "recorded-pass"},
    "timing": {"netlist": "N2", "assumptions": "A1", "status": "recorded-pass"},
    "board": {"status": "not-run"},
}


def evaluate(job, records):
    expected_export = {"source": job["source"], "parameters": job["parameters"],
                       "assumptions": job["assumptions"], "id": job["export"]}
    if records["export"] != expected_export:
        return "stale-export"
    b = records["binding"]
    if (b["export"], b["netlist"], b["library"]) != (job["export"], job["netlist"], job["library"]):
        return "stale-binding"
    if not b["bound"]:
        return "unbound"
    f = records["functional"]
    if (f["reference"], f["netlist"], f["assumptions"]) != (job["reference"], job["netlist"], job["assumptions"]):
        return "stale-functional"
    if f["status"] != "recorded-pass":
        return "functional-not-passed"
    t = records["timing"]
    if (t["netlist"], t["assumptions"]) != (job["netlist"], job["assumptions"]):
        return "stale-timing"
    if t["status"] != "recorded-pass":
        return "timing-not-passed"
    return "matching-records"


def main():
    # Fixed expected labels form the oracle; records are supplied independently.
    cases = [("nominal", MATCHING, "matching-records")]
    old_timing = deepcopy(MATCHING)
    old_timing["timing"]["netlist"] = "N1"
    cases.append(("old report", old_timing, "stale-timing"))
    unbound = deepcopy(MATCHING)
    unbound["binding"]["bound"] = False
    cases.append(("unbound model", unbound, "unbound"))
    bad_assumption = deepcopy(MATCHING)
    bad_assumption["functional"]["assumptions"] = "A0"
    cases.append(("old comparison assumptions", bad_assumption, "stale-functional"))
    failed = deepcopy(MATCHING)
    failed["timing"]["status"] = "failed"
    cases.append(("failed timing", failed, "timing-not-passed"))
    for name, records, expected in cases:
        actual = evaluate(JOB, records)
        assert actual == expected, (name, actual, expected)
    assert MATCHING["board"]["status"] == "not-run"
    print("EX-107: 5 fictional assignment cases pass; board remains not-run")


if __name__ == "__main__":
    main()
