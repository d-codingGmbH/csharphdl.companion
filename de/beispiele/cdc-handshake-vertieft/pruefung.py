#!/usr/bin/env python3
"""Ideal digital teaching model only; no product, tool, or physical CDC claim."""

if not __debug__:
    raise SystemExit("Do not run this assert-based check with Python optimization (-O).")

# Times, source and destination clocks, and the offered value are fixed stimuli.
# Expected observations are independently written down for every clock edge.
SCHEDULE = [(t, 'S' if t % 4 == 1 else 'D') for t in range(1, 42, 2)]
EXPECTED = [
    (1, 'S', 1, 0xA5, 0, 0, 0, 0, 0, None),
    (3, 'D', 1, 0xA5, 1, 0, 0, 0, 0, None),
    (5, 'S', 1, 0xA5, 1, 0, 0, 0, 0, None),
    (7, 'D', 1, 0xA5, 1, 1, 0, 0, 0, None),
    (9, 'S', 1, 0xA5, 1, 1, 0, 0, 0, None),
    (11, 'D', 1, 0xA5, 1, 1, 1, 0, 0, 0xA5),
    (13, 'S', 1, 0xA5, 1, 1, 1, 1, 0, 0xA5),
    (15, 'D', 1, 0xA5, 1, 1, 1, 1, 0, 0xA5),
    (17, 'S', 1, 0xA5, 1, 1, 1, 1, 1, 0xA5),
    (19, 'D', 1, 0xA5, 1, 1, 1, 1, 1, 0xA5),
    (21, 'S', 0, 0xA5, 1, 1, 1, 1, 1, 0xA5),
    (23, 'D', 0, 0xA5, 0, 1, 1, 1, 1, 0xA5),
    (25, 'S', 0, 0xA5, 0, 1, 1, 1, 1, 0xA5),
    (27, 'D', 0, 0xA5, 0, 0, 1, 1, 1, 0xA5),
    (29, 'S', 0, 0xA5, 0, 0, 1, 1, 1, 0xA5),
    (31, 'D', 0, 0xA5, 0, 0, 0, 1, 1, 0xA5),
    (33, 'S', 0, 0xA5, 0, 0, 0, 0, 1, 0xA5),
    (35, 'D', 0, 0xA5, 0, 0, 0, 0, 1, 0xA5),
    (37, 'S', 0, 0xA5, 0, 0, 0, 0, 0, 0xA5),
    (39, 'D', 0, 0xA5, 0, 0, 0, 0, 0, 0xA5),
    (41, 'S', 0, 0xA5, 0, 0, 0, 0, 0, 0xA5),
]


def model(violate=False):
    req = ack = r1 = r2 = a1 = a2 = 0
    data = 0
    captured = None
    ready = True
    ready_again = None
    observations = []
    captures = []
    for t, domain in SCHEDULE:
        if domain == 'S':
            # All RHS use pre-edge values, even when multiple states change.
            old_a1, old_a2 = a1, a2
            a1, a2 = ack, old_a1
            if t == 1 and ready:
                req, data, ready = 1, 0xA5, False
            elif violate and t == 9:
                data = 0x3C  # forbidden before returned acknowledgement
            elif req and old_a2:
                req = 0
            elif not req and not old_a2:
                if not ready:
                    ready_again = t
                ready = True
        else:
            old_r1, old_r2 = r1, r2
            r1, r2 = req, old_r1
            if old_r2 and not ack:
                captured = data
                captures.append((t, captured))
                ack = 1
            elif not old_r2 and ack:
                ack = 0
        observations.append((t, domain, req, data, r1, r2, ack, a1, a2, captured))
    return observations, captures, ready_again


def main():
    observed, captures, ready_again = model()
    assert observed == EXPECTED, 'ideal edge sequence differs from handwritten table'
    assert captures == [(11, 0xA5)] and ready_again == 41
    bad, bad_captures, _ = model(violate=True)
    assert bad_captures == [(11, 0x3C)]
    assert bad[4][3] != EXPECTED[4][3] and bad_captures != captures
    print('ideal digital model: 21 edge states, one transfer A5, ready at t=41')
    print('counterexample: early data change produces 3C at destination t=11')
    print('scope: chosen host trace only; no physical CDC, timing or HDL execution')


if __name__ == '__main__':
    main()
