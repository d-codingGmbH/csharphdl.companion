"""EX-057: check a bounded, independently specified host model."""


def step(state, reset, enable):
    p, q, y, z = state
    p_next, q_next = ((0, 0) if reset else ((1, p) if enable else (p, q)))
    d0 = state
    d1 = (p_next, q_next, y, z)
    y_next = p_next ^ q_next
    d2 = (p_next, q_next, y_next, z)
    d3 = (p_next, q_next, y_next, 1 - y_next)
    return [d0, d1, d2, d3]


def main():
    # The expected values come from the two separate tables in the chapter.
    cases = [
        ((0, 0, 0, 1), 0, 1, [(0,0,0,1),(1,0,0,1),(1,0,1,1),(1,0,1,0)]),
        ((1, 0, 1, 0), 0, 1, [(1,0,1,0),(1,1,1,0),(1,1,0,0),(1,1,0,1)]),
        ((1, 0, 1, 0), 1, 1, [(1,0,1,0),(0,0,1,0),(0,0,0,0),(0,0,0,1)]),
        ((0, 0, 0, 1), 0, 0, [(0,0,0,1)] * 4),
    ]
    for old, reset, enable, expected in cases:
        assert step(old, reset, enable) == expected
    # The separate combinational feedback loop x := NOT x has no binary fixed point.
    for initial in (0, 1):
        states = [initial]
        for _ in range(8):
            states.append(1 - states[-1])
        assert all(a != b for a, b in zip(states, states[1:]))
        assert states[0] == states[2] == states[4] == states[6] == states[8]
    print('EX-057: checked 4 phase traces and 2 counterexamples with oscillating feedback.')


if __name__ == '__main__':
    main()
