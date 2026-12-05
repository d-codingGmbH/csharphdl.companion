#!/usr/bin/env python3
"""Checks a fictional planning manifest, not real files or ASIC results."""
import copy
import json
from pathlib import Path

EXPECTED_ARTIFACTS = {
    "source-description", "interface-contract", "logical-netlist",
    "timing-constraints", "liberty-view", "physical-abstract-view",
    "technology-profile", "dft-plan", "verification-plan",
}
EXPECTED_ROLES = {"design", "physical", "dft", "verification", "technology"}
EXPECTED_CHECKS = {"simulation", "synthesis", "formal-equivalence",
                   "dft-insertion", "physical-signoff"}


def validate(p):
    if p.get("kind") != "fictional-asic-handoff-manifest":
        raise ValueError("wrong manifest kind")
    if p.get("boundary") != "post-synthesis-pre-dft":
        raise ValueError("wrong boundary")
    if not all(p.get(k) for k in ("package_id", "top", "target", "source_configuration", "netlist_id")):
        raise ValueError("missing assignment identity")
    if set(p.get("roles", {})) != EXPECTED_ROLES or not all(p["roles"].values()):
        raise ValueError("missing responsible role")
    artifacts = p.get("artifacts", [])
    ids = [a.get("id") for a in artifacts]
    roles = [a.get("role") for a in artifacts]
    if None in ids or len(set(ids)) != len(ids) or set(roles) != EXPECTED_ARTIFACTS or len(roles) != len(EXPECTED_ARTIFACTS):
        raise ValueError("missing or duplicate artifact")
    for a in artifacts:
        if a.get("owner") not in EXPECTED_ROLES:
            raise ValueError("unknown artifact owner")
        if a.get("status") != "planned":
            raise ValueError("artifact delivery not established")
        if a["role"] in {"source-description", "interface-contract"} and a.get("configuration") != p["source_configuration"]:
            raise ValueError("configuration mismatch")
        if a["role"] in {"logical-netlist", "liberty-view", "physical-abstract-view", "technology-profile"} and a.get("target") != p["target"]:
            raise ValueError("target mismatch")
        if a["role"] == "logical-netlist" and (a["id"] != p["netlist_id"] or a.get("dft_stage") != "pre-dft"):
            raise ValueError("netlist identity or DFT stage mismatch")
        if a["role"] in {"timing-constraints", "dft-plan", "verification-plan"} and a.get("netlist_id") != p["netlist_id"]:
            raise ValueError("netlist reference mismatch")
    checks = p.get("checks", [])
    if {x.get("kind") for x in checks} != EXPECTED_CHECKS or len(checks) != len(EXPECTED_CHECKS):
        raise ValueError("missing or duplicate check")
    for check in checks:
        if check.get("owner") not in EXPECTED_ROLES:
            raise ValueError("unknown check owner")
        if check.get("status") != "planned" or check.get("evidence") is not None:
            raise ValueError("unsupported execution claim")


def main():
    p = json.loads((Path(__file__).parent / "package.json").read_text(encoding="utf-8"))
    validate(p)
    print("PASS: fictional planned package is internally consistent")
    tests = []
    def case(name, change, expected):
        altered = copy.deepcopy(p)
        change(altered)
        tests.append((name, altered, expected))
    case("missing Liberty view", lambda x: x["artifacts"].pop(4), "missing or duplicate artifact")
    case("wrong target", lambda x: x["artifacts"][5].update(target="OTHER"), "target mismatch")
    case("wrong netlist", lambda x: x["artifacts"][3].update(netlist_id="NET-OLD"), "netlist reference mismatch")
    case("post-DFT at pre-DFT boundary", lambda x: x["artifacts"][2].update(dft_stage="post-dft"), "netlist identity or DFT stage mismatch")
    case("claimed execution", lambda x: x["checks"][2].update(status="passed"), "unsupported execution claim")
    case("missing role", lambda x: x["roles"].pop("physical"), "missing responsible role")
    case("duplicate id", lambda x: x["artifacts"][0].update(id="IFACE-A"), "missing or duplicate artifact")
    for name, altered, expected in tests:
        try:
            validate(altered)
        except ValueError as err:
            if str(err) != expected:
                raise AssertionError(f"{name}: unexpected diagnostic {err}") from err
            print(f"detected {name}: {err}")
        else:
            raise AssertionError(f"{name}: negative test was not detected")
    print(f"PASS: {len(tests)} deliberate negative cases detected")


if __name__ == "__main__":
    main()
