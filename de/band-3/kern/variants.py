"""Apply only the two transitions studied in EX-152 through EX-154."""

VARIANTS = ("LP-02", "LP-02-A", "LP-02-B", "LP-02-C")
CONTROLLER = "rv32i-kern/Controller.cs"
TRANSITIONS = (("FetchAccepted", 1, 2), ("DataAccepted", 4, 5))


def removed(variant):
    return dict(zip(VARIANTS, ((), (1,), (4,), (1, 4))))[variant]


def changed(source, variant):
    """Return a new controller text. The original source stays untouched."""
    skip = removed(variant)
    for signal, slow, fast in TRANSITIONS:
        pattern = f"if (Hw.Is1(Hw.Read({signal}))) next = Hw.U<W3>"
        before = f"{pattern}({slow});"
        if source.count(before) != 1:
            raise ValueError(f"Expected a single {signal} transition in {CONTROLLER}")
        if slow in skip:
            source = source.replace(before, f"{pattern}({fast});")
    return source
