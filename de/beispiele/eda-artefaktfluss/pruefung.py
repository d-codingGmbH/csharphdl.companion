#!/usr/bin/env python3
"""Validate a deliberately small teaching graph, not tool or file authenticity."""
import copy
import json
from pathlib import Path

GRAPH = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))["nodes"]
# Independent acceptance contract for this experiment. These are role names,
# not a general-purpose EDA schema or an assertion about the contents of files.
ROLES = {
    "elaboration": ("source", "configuration"),
    "export": ("elaboration", "exporter"),
    "netlist": ("export", "synthesizer", "library", "constraints"),
    "report": ("netlist", "constraints"),
}
LEAVES = {"source", "configuration", "exporter", "synthesizer", "library", "constraints"}


def validate(nodes, top, expected_configuration):
    seen_configurations = set()
    seen_constraints = set()
    visiting = set()

    def visit(name):
        if name not in nodes:
            raise ValueError(f"missing node: {name}")
        if name in visiting:
            raise ValueError(f"cycle at {name}")
        node = nodes[name]
        kind, inputs = node["kind"], node["inputs"]
        if kind in LEAVES:
            if inputs:
                raise ValueError(f"unexpected inputs for {name}")
            if kind == "configuration":
                seen_configurations.add(name)
            if kind == "constraints":
                seen_constraints.add(name)
            return kind
        if kind not in ROLES:
            raise ValueError(f"unknown kind for {name}")
        visiting.add(name)
        input_kinds = tuple(visit(parent) for parent in inputs)
        visiting.remove(name)
        if input_kinds != ROLES[kind]:
            raise ValueError(f"wrong input roles for {name}: {input_kinds}")
        return kind

    if visit(top) != "report":
        raise ValueError("top is not a report")
    if seen_configurations != {expected_configuration}:
        raise ValueError(f"configuration mismatch: {seen_configurations}")
    if len(seen_constraints) != 1:
        raise ValueError(f"constraint mismatch: {seen_constraints}")


def must_fail(nodes, top, configuration, label, expected_error):
    try:
        validate(nodes, top, configuration)
    except ValueError as exc:
        if not str(exc).startswith(expected_error):
            raise AssertionError(f"wrong diagnostic for {label}: {exc}") from exc
        print(f"detected {label}: {exc}")
        return
    raise AssertionError(f"negative case not detected: {label}")


def main():
    validate(GRAPH, "report-A", "config-A")
    validate(GRAPH, "report-B", "config-B")
    print("accepted: 2 consistent teaching graphs")
    stale = copy.deepcopy(GRAPH)
    stale["report-A"]["inputs"][0] = "net-B"
    must_fail(stale, "report-A", "config-A", "wrong variant/netlist association", "configuration mismatch: {'config-B'}")
    wrong_export = copy.deepcopy(GRAPH)
    wrong_export["hdl-A"]["inputs"][0] = "elab-B"
    must_fail(wrong_export, "report-A", "config-A", "wrong elaboration", "configuration mismatch: {'config-B'}")
    absent = copy.deepcopy(GRAPH)
    del absent["library-1"]
    must_fail(absent, "report-A", "config-A", "missing library", "missing node: library-1")
    no_constraints = copy.deepcopy(GRAPH)
    no_constraints["net-A"]["inputs"].pop()
    must_fail(no_constraints, "report-A", "config-A", "missing constraint role", "wrong input roles for net-A:")
    cycle = copy.deepcopy(GRAPH)
    cycle["hdl-A"]["inputs"][0] = "hdl-A"
    must_fail(cycle, "report-A", "config-A", "cycle", "cycle at hdl-A")
    different_constraints = copy.deepcopy(GRAPH)
    different_constraints["constraints-2"] = {"kind": "constraints", "inputs": []}
    different_constraints["report-A"]["inputs"][1] = "constraints-2"
    must_fail(different_constraints, "report-A", "config-A", "inconsistent constraints", "constraint mismatch:")


if __name__ == "__main__":
    main()
