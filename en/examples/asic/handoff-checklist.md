# EX-020 — Checklist for a planned ASIC handoff

Use this teaching checklist as a starting point for agreeing on a handoff contract. The example manifest records the inventory and assumptions. The technical files described below are deliverables for an actual handoff. The project partners must agree on responsibilities, formats and acceptance criteria.

## Contents and interfaces

| Manifest role | Items to agree on and check before an actual handoff |
| --- | --- |
| `rtl-export` | Approved source or export revision, top-level unit, file list, parameters, dependencies, versions, known limitations and required black boxes. |
| `interface-contract` | Port names, widths and directions, clocks, reset assertion and release, protocol, data stability, cancellation and the ready path. Identify changes relative to the reference contract. |
| `timing-constraints` | Clock and edge relationships, minimum and maximum input and output delays, uncertainties, operating modes, justified exceptions and responsibility for outstanding values. |
| `technology-profile` | Agreed target technology, permitted libraries and PDK versions, supported corners and operating conditions, license rights, and compatibility between libraries and tools. |
| `verification-plan` | Requirements, reference model, test and coverage plans, observation phases, backpressure and reset, equivalence strategy, clock- and reset-domain crossings (CDC/RDC) and remaining limitations. |
| `report-index` | Reports and check results tied to the design and job that produced them, including versions, run status, outstanding warnings, exceptions and owners. |

These six roles form a small teaching inventory. Depending on the handoff stage, the partners may also need design-for-test (DFT) requirements, test modes, physical interfaces, a power architecture, physical libraries, assumptions about placement, power delivery and integrity, layout data, and manufacturing documentation. Record in writing who produces each item and which checks the recipient expects.

## Proposed review

1. **Configuration.** LP-01, a width of 8 and a 100 MHz clock are the assumptions for this example. Select the actual device or technology profile, libraries, external delays and supported operating modes before specifying an implementation job.
2. **Contract.** Both sender and receiver follow the ready/valid rules, including synchronous cancellation by reset without counting a transfer. Include the combinational path from `out_ready` to `in_ready` in interface and timing planning. Excluding it requires a justification.
3. **Checks.** Verify functionality and interfaces against the agreed revision using suitable tests or formal methods. Assess timing coverage, exceptions, CDC/RDC, reset, technology and library assumptions, and any additional project-specific checks separately.
4. **Delivery.** Identify each required artifact by role, version, origin, integrity information and associated configuration. Tie reports to the revision examined and identify missing or failed checks. An integrity value on its own cannot establish authenticity or technical correctness.
5. **Acceptance.** Document deviations, outstanding issues, exceptions, owners and the acceptance criteria agreed by the partners. Physical sign-off requires more than an export, a passing individual report or a structurally complete manifest.

All six entries in this inventory are `planned` and their artifacts are `null`. These entries claim no delivered files or reports and no executed checks. This plan specifies no actual library or PDK. Synthesis, timing analysis, sign-off and approval for manufacture are outside its scope.
