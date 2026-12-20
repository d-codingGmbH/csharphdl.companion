from forecast import MODES, PHASES


def trials():
    for m in MODES:
        for phase in PHASES:
            yield m, phase, 0
        yield m, 3, 2
        if m != "cpu":
            yield m, 3, 1
