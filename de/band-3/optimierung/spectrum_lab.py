"""One LP-03 channel after decimation. All amplitudes refer to input codes.

Compare two windows on identical quantized blocks. The reference is a direct
complex sum on the exact integer FFT input, independent of the FFT implementation.
"""
from cmath import exp
from dataclasses import dataclass
from math import cos, floor, log10, pi, sin
from fft64 import fft64


RATE = 625_000
N = 64
UNIT = 1 << 14
CASES = {"C": (4, 0), "L": (4.5, 0), "S+": (4.5, 16), "S-": (4.5, -16)}


def nearest(x):
    magnitude = floor(abs(x) + 0.5)
    return -magnitude if x < 0 else magnitude


def block(bin_number, weak):
    result = []
    for n in range(N):
        a = 2*pi*n/N
        sample = nearest(1024*cos(a*bin_number) + weak*sin(a*8))
        if not -2048 <= sample <= 2047:
            raise ValueError("input would clip")
        result.append(sample)
    return result


def weights(window):
    if window == "rect":
        return [UNIT]*N
    if window == "hann":
        return [nearest(UNIT*(1-cos(2*pi*n/N))/2) for n in range(N)]
    raise ValueError("unknown window")


def windowed(codes, taps):
    if len(codes) != 64 or len(taps) != 64:
        raise ValueError("block length")
    samples = []
    for x, w in zip(codes, taps):
        if type(x) is not int or not -2048 <= x <= 2047:
            raise ValueError("input code")
        if type(w) is not int or not 0 <= w <= 16384:
            raise ValueError("window weight")
        p = 16*x*w
        y = (abs(p) + 8192) // 16384
        samples.append((-y if p < 0 else y, 0))
    return samples


def reference(samples):
    """Normalized DFT by direct summation for each frequency."""
    if len(samples) != N:
        raise ValueError("block length")
    return [sum(complex(r, i)*exp(-2j*pi*k*n/N)
                for n, (r, i) in enumerate(samples))/N for k in range(N)]


def phasor(z, k, gain):
    """One-sided vector in input codes, real input only."""
    if not 0 <= k <= 32 or gain <= 0:
        raise ValueError("bin or gain")
    factor = 1 if k in (0, 32) else 2
    return factor*z/(16*gain)


def detected(peak):
    return peak[8] >= 12 and peak[8] > max(peak[7], peak[9])


@dataclass(frozen=True)
class Spectrum:
    gain: float
    fixed: tuple
    direct: tuple

    @property
    def error(self):
        # All 64 complex results, in raw FFT output units.
        return max(abs(a-b) for a, b in zip(self.fixed, self.direct))

    def amplitudes(self, use_direct=False):
        values = self.direct if use_direct else self.fixed
        return [abs(phasor(values[k], k, self.gain)) for k in range(33)]


def analyze(codes, window):
    taps = weights(window)
    samples = windowed(codes, taps)
    fixed = tuple(complex(r, i) for r, i in fft64(samples))
    if len(fixed) != N:
        raise ValueError("FFT output length")
    return Spectrum(sum(taps)/(N*UNIT), fixed, tuple(reference(samples)))


def main():
    print("case, window, gain, bins 4/5/7/8/9, DFT bin 8, max error, detected")
    for label, args in CASES.items():
        values = block(*args)
        for window in ("rect", "hann"):
            result = analyze(values, window)
            peak = result.amplitudes()
            direct = result.amplitudes(use_direct=True)
            print(label, window, result.gain,
                  [round(peak[k], 4) for k in (4, 5, 7, 8, 9)],
                  round(direct[8], 4), round(result.error, 4), detected(peak))
            if label == "L":
                print("loss dB", -20*log10(max(peak)/1024))
            print("bin 8 vector", phasor(result.fixed[8], 8, result.gain))


if __name__ == "__main__":
    main()
