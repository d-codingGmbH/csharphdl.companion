"""EX-105: finite host check of explicitly local teaching contracts."""
if not __debug__:
    raise RuntimeError("EX-105 requires Python assertions; do not use python -O")

VALUES = "01XZ"
# Rows and columns 0, 1, X, Z.  This fixed table is the independent oracle.
RESOLUTION = ("0XX0", "X1X1", "XXXX", "01XZ")
LOGICAL_EQ = ("10XX", "01XX", "XXXX", "XXXX")


def resolve(a, b):
    active = {a, b} - {"Z"}
    if not active:
        return "Z"
    if "X" in active or active == {"0", "1"}:
        return "X"
    return active.pop()


def logical_eq(a, b):
    return "X" if a in "XZ" or b in "XZ" else str(int(a == b))


def signed4(n):
    return n - 16 if n >= 8 else n


def extend_sign(n):
    return n | 0xF0 if n & 8 else n


def extend_zero(n):
    return n


def signed8(n):
    return n - 256 if n >= 128 else n


def observe(q, a, b):
    """R applies q'=1; each K round simultaneously reads old q,a."""
    trace = [("S", q, a, b)]
    q = 1
    trace.append(("R", q, a, b))
    for phase in ("K1", "K2", "K3"):
        new_a, new_b = 1 - q, 1 - a
        a, b = new_a, new_b
        trace.append((phase, q, a, b))
    trace.append(("B", q, a, b))
    return trace


def main():
    for i, a in enumerate(VALUES):
        for j, b in enumerate(VALUES):
            assert resolve(a, b) == RESOLUTION[i][j]
            assert logical_eq(a, b) == LOGICAL_EQ[i][j]
    assert resolve("0", "1") == "X"
    assert logical_eq("X", "X") == "X"  # exact-symbol equality differs
    assert "X" == "X"
    for n in range(16):
        assert signed8(extend_sign(n)) == signed4(n)
        assert extend_zero(n) == n
    assert extend_sign(15) == 255 and extend_zero(15) == 15
    # Purposeful defect: zero extension in place of signed extension.
    bad = [n for n in range(16) if signed8(extend_zero(n)) != signed4(n)]
    assert bad == list(range(8, 16))
    expected = [("S", 0, 1, 0), ("R", 1, 1, 0),
                ("K1", 1, 0, 0), ("K2", 1, 0, 1),
                ("K3", 1, 0, 1), ("B", 1, 0, 1)]
    trace = observe(0, 1, 0)
    assert trace == expected
    assert trace[1][3] != trace[-1][3]  # premature R observation detects old b
    assert trace[-2][1:] == trace[-1][1:]  # confirmed fixed point
    print("EX-105: 16 conversions, 16 resolution and equality pairs, trace and two fault checks passed")


if __name__ == "__main__":
    main()
