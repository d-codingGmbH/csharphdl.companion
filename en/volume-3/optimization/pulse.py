"""EX-172. A full-swing XOR glitch and a capacitive load model."""
from activity import phase_trace, phase_count


def charges(sequence):
    return sum(a == 0 and b == 1 for a, b in zip(sequence, sequence[1:]))


if __name__ == "__main__":
    for words in ((1, 2), (1, 0, 2)):
        output = [((w >> 1) ^ w) & 1 for w in words]
        print("EX-172", output, 20 * charges(output), "fJ")
    for variant in ("LP-02", "LP-02-C"):
        trace = phase_trace(variant, 2)
        cycles, changes = phase_count(trace)
        print(variant, cycles, 20 * changes // 2, "fJ")
