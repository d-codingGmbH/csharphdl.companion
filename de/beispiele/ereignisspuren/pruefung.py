#!/usr/bin/env python3
"""EX-044: explicit teaching traces; no HDL simulator or timing run."""


def register_edge(q, r, reset, enable):
    old = (q, r)
    pending = (0, 0) if reset else (old[::-1] if enable else old)
    return pending


def settle(a, b, p, z, limit=8):
    """Each round reads the previous complete snapshot; equality ends K."""
    rounds = []
    for _ in range(limit):
        after = (1 - a, p & b)
        rounds.append(after)
        if after == (p, z):
            return rounds, True
        p, z = after
    return rounds, False


def main():
    # External expected trace, including pre-edge state and post-commit result.
    register_cases = [
        (1, 0, 1, (0, 1), (1, 0), 1),
        (2, 0, 0, (1, 0), (1, 0), 1),
        (3, 1, 1, (1, 0), (0, 0), 0),
    ]
    q, r = 0, 1
    for t, reset, enable, before, expected, expected_c in register_cases:
        assert (q, r) == before, (t, q, r)
        q, r = register_edge(q, r, reset, enable)
        assert (q, r) == expected and (q & (1-r)) == expected_c, t

    # Expected traces enumerate each simultaneous round; final repeated row
    # witnesses convergence and is not another physical instant.
    rounds, stable = settle(1, 1, 1, 0)
    assert stable and rounds == [(0, 1), (0, 0), (0, 0)], rounds
    rounds2, stable2 = settle(0, 0, *rounds[-1])
    assert stable2 and rounds2 == [(1, 0), (1, 0)], rounds2
    limited, stable3 = settle(1, 1, 1, 0, limit=2)
    assert limited == [(0, 1), (0, 0)] and not stable3

    # Local oscillator w_next = not w never reaches a fixed point.
    w = 0
    osc = []
    for _ in range(6):
        w = 1 - w
        osc.append(w)
    assert osc == [1, 0, 1, 0, 1, 0]
    print('PASS: three register edges with shared old state, reset/enable priority.')
    print('PASS: t=10 rounds (0,1),(0,0),(0,0); t=20 rounds (1,0),(1,0).')
    print('PASS: round limit does not certify stability; six oscillator updates do not converge.')
    print('Host teaching model only; no HDL simulator or timing run.')


if __name__ == '__main__':
    main()
