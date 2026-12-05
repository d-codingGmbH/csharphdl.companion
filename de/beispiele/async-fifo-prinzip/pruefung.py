#!/usr/bin/env python3
"""Digitale FIFO-Lehrspur, keine metastabile oder physische Simulation."""

if not __debug__:
    raise SystemExit('Nicht mit python -O ausführen: Assertions sind erforderlich.')

DEPTH = 4
MASK = 2 * DEPTH - 1

def gray(n):
    return n ^ (n >> 1)

def binary(g):
    n = 0
    while g:
        n ^= g
        g >>= 1
    return n

# Keine gleichzeitigen Flanken. W: Daten oder None; R: Ausgabewunsch als bool.
EVENTS = [
    (1, 'W', 'A'), (2, 'W', 'B'), (3, 'R', True), (4, 'W', 'C'),
    (5, 'W', 'D'), (6, 'W', 'E'), (7, 'R', True), (8, 'R', True),
    (9, 'W', 'E'), (10, 'W', 'E'), (11, 'R', True), (12, 'R', True),
    (13, 'R', True), (14, 'R', True), (15, 'W', 'E'), (16, 'W', 'F'),
    (17, 'R', True), (18, 'R', True), (19, 'W', 'F'), (20, 'R', True),
    (21, 'R', True), (22, 'W', 'G'), (23, 'R', True), (24, 'R', True),
    (25, 'R', True), (26, 'W', 'H'), (27, 'R', True), (28, 'R', True), (29, 'R', True)
]

def run(unsafe=False):
    w = r = 0
    # Erste und zweite Synchronisatorstufe je Richtung; gespeicherte Graywerte.
    w_at_r1 = w_at_r2 = r_at_w1 = r_at_w2 = 0
    memory = [None] * DEPTH
    reference = []
    lines = []
    violations = []
    pending_offer = None
    for t, domain, request in EVENTS:
        if domain == 'W':
            if pending_offer is not None and request != pending_offer:
                raise AssertionError('unaccepted write offer changed')
            # Flag wird aus den VOR der Flanke sichtbaren Zuständen berechnet.
            seen_r = binary(r_at_w2)
            full = ((w - seen_r) & MASK) == DEPTH
            accept = request is not None and (not full or unsafe)
            if accept:
                if len(reference) == DEPTH:
                    violations.append((t, 'overwrite'))
                memory[w % DEPTH] = request
                reference.append(request)
                w = (w + 1) & MASK
            pending_offer = request if request is not None and not accept else None
            r_at_w2, r_at_w1 = r_at_w1, gray(r)
            lines.append((t, domain, request, int(full), int(accept), '-', w, r, binary(r_at_w2), '-'))
        else:
            seen_w = binary(w_at_r2)
            empty = r == seen_w
            accept = bool(request) and not empty
            value = '-'
            if accept:
                value = memory[r % DEPTH]
                expected = reference.pop(0)
                if value != expected:
                    violations.append((t, f'{value}!={expected}'))
                r = (r + 1) & MASK
            w_at_r2, w_at_r1 = w_at_r1, gray(w)
            lines.append((t, domain, int(request), int(empty), int(accept), value, w, r, '-', binary(w_at_r2)))
    return lines, violations, reference

if __name__ == '__main__':
    lines, errors, remaining = run()
    assert not errors and not remaining
    # Von der tabellarischen Handrechnung festgelegte Schlüsselzustände.
    expected = {
        6: (6, 'W', 'E', 1, 0, '-', 4, 0, 0, '-'),
        8: (8, 'R', 1, 0, 1, 'A', 4, 1, '-', 4),
        9: (9, 'W', 'E', 1, 0, '-', 4, 1, 0, '-'),
        10: (10, 'W', 'E', 1, 0, '-', 4, 1, 1, '-'),
        15: (15, 'W', 'E', 0, 1, '-', 5, 4, 1, '-'),
        16: (16, 'W', 'F', 1, 0, '-', 5, 4, 4, '-'),
        19: (19, 'W', 'F', 0, 1, '-', 6, 4, 4, '-'),
        26: (26, 'W', 'H', 0, 1, '-', 0, 7, 5, '-'),
        28: (28, 'R', 1, 1, 0, '-', 0, 7, '-', 0),
        29: (29, 'R', 1, 0, 1, 'H', 0, 0, '-', 0),
    }
    for edge, expected_row in expected.items():
        assert lines[edge - 1] == expected_row, (edge, lines[edge - 1], expected_row)
    assert [row[5] for row in lines if row[1] == 'R' and row[4]] == list('ABCDEFGH')
    assert any(row[1] == 'W' and row[3] and row[2] for row in lines)
    assert any(row[1] == 'R' and row[3] and row[2] for row in lines)
    bad_lines, bad_errors, _ = run(unsafe=True)
    assert bad_errors
    print('t domain request full/empty accepted output w r seen-r-after seen-w-after')
    for row in lines:
        print(*row)
    print('Fehlerfall ohne Vollsperre:', bad_errors)
    print('Nur die definierte digitale Spur wurde geprüft; keine CDC-/Metastabilitätsanalyse.')
