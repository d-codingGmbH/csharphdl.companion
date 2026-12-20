"""LP-03: tone tests on one of the four independent channels, Python 3.10+."""
from dataclasses import dataclass
from math import cos, floor, hypot, pi, sin


FS = 2_500_000
TAPS = tuple(range(1, 9)) + tuple(range(8, 0, -1))
SCALE = 64
PEAK = 1024
DC = sum(TAPS) / SCALE
USEFUL_MIN = PEAK * DC * 0.94
ALIAS_MAX = 8
BOUND = 2 * (0.5 * sum(abs(h) for h in TAPS) / SCALE + 0.5)


def gain(frequency):
    """Linear magnitude before rounding and saturation, in output/input codes."""
    w = 2 * pi * frequency / FS
    return abs(sum(2 * TAPS[i] * cos((7.5 - i) * w) for i in range(8)) / SCALE)


def sample(tick):
    """One of 64 sine phases, rounded to the closest code."""
    real = PEAK * sin(2 * pi * (tick % 64) / 64)
    code = floor(abs(real) + 0.5)
    return -code if real < 0 else code


def output_code(total):
    q = (abs(total) + 32) // 64
    return max(-2048, min(2047, -q if total < 0 else q))


def project(values):
    if len(values) != 64:
        raise ValueError("one block required")
    s = sum(y * sin(2*pi*m/16) for m, y in enumerate(values)) / 32
    c = sum(y * cos(2*pi*m/16) for m, y in enumerate(values)) / 32
    return s, c, hypot(s, c)


@dataclass(frozen=True)
class Tone:
    k: int
    raw: tuple
    totals: tuple
    codes: tuple

    @property
    def linear(self):
        return PEAK * gain(self.k * FS / 64)

    @property
    def passes(self):
        if self.k == 16:
            return None  # DC control, never grade it as a passband-frequency tone.
        if self.k == 1:
            return self.linear >= USEFUL_MIN
        return project(self.codes)[2] <= ALIAS_MAX


def tone(k, phase=0):
    """Direct full-rate integer convolution. Retain the second 64-result block."""
    if k not in (1, 15, 16, 17) or type(phase) is not int:
        raise ValueError("test tone or initial phase")
    x = [sample(k*n + phase) for n in range(512)]
    # Include the partial windows of the first block; negative indices mean zero.
    totals = [sum(TAPS[i] * x[n-i] for i in range(min(16, n+1))) for n in range(512)]
    kept = tuple(totals[259::4])
    return Tone(k, tuple(x[259::4]), kept, tuple(map(output_code, kept)))


def main():
    print("k, Hz, linear, quantised input, integer output, first eight codes")
    for k in (1, 15, 17):
        t = tone(k)
        ideal_output = [p / SCALE for p in t.totals]
        print(k, k * FS / 64, t.linear, project(ideal_output)[2],
              project(t.codes)[2], t.codes[:8])
        print("within test limit", t.passes)
    centre = tone(16)
    if tone(15).raw != tone(17).raw or centre.raw != (-PEAK,) * 64 or any(centre.codes):
        raise AssertionError("incorrect decimation phase or notch")
    for phase in range(64):
        for k in (1, 15, 17):
            t = tone(k, phase)
            if abs(project(t.codes)[2] - t.linear) > BOUND or t.passes != (k != 17):
                raise AssertionError((k, phase))
    print("DC control and 192 phase trials passed")


if __name__ == "__main__":
    main()
