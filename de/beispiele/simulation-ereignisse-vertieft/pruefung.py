"""EX-057: Prüft ein separat formuliertes, begrenztes Hostlehrmodell."""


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
    # Sollwerte stammen aus den beiden getrennten, im Kapitel gesetzten Tabellen.
    cases = [
        ((0, 0, 0, 1), 0, 1, [(0,0,0,1),(1,0,0,1),(1,0,1,1),(1,0,1,0)]),
        ((1, 0, 1, 0), 0, 1, [(1,0,1,0),(1,1,1,0),(1,1,0,0),(1,1,0,1)]),
        ((1, 0, 1, 0), 1, 1, [(1,0,1,0),(0,0,1,0),(0,0,0,0),(0,0,0,1)]),
        ((0, 0, 0, 1), 0, 0, [(0,0,0,1)] * 4),
    ]
    for old, reset, enable, expected in cases:
        assert step(old, reset, enable) == expected
    # Separate kombinatorische Rückkopplung x := NOT x besitzt keinen binären Fixpunkt.
    for initial in (0, 1):
        states = [initial]
        for _ in range(8):
            states.append(1 - states[-1])
        assert all(a != b for a, b in zip(states, states[1:]))
        assert states[0] == states[2] == states[4] == states[6] == states[8]
    print('EX-057: 4 Phasenspuren und 2 periodische Gegenfälle geprüft')


if __name__ == '__main__':
    main()
