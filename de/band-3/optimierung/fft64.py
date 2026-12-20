"""EX-217/218. A 64-point radix-2 DIT FFT with one rounded shift per stage.

fft64 and dft take 64 pairs (real, imaginary) of signed 16-bit integers.
The output order is natural. Both transforms include the factor 1/64.
"""
from math import cos, floor, fsum, pi, sin


N = 64
SCALE = 16384
RATE = 625000


def nearest(x):
    """For generating real-valued test inputs and twiddles only."""
    y = floor(abs(x) + 0.5)
    return -y if x < 0 else y


def twiddle(k):
    if type(k) is not int:
        raise ValueError("integer twiddle index")
    angle = -2*pi*(k % N)/N
    return nearest(SCALE*cos(angle)), nearest(SCALE*sin(angle))


def reverse6(i):
    if type(i) is not int or not 0 <= i < 64:
        raise ValueError("six-bit index")
    return int(f"{i:06b}"[::-1], 2)


def _check(pair, lo, hi):
    if len(pair) != 2 or any(type(v) is not int or not lo <= v <= hi for v in pair):
        raise ValueError("component out of range")


def quantize(x):
    value = (abs(x) + 16384) // 32768
    if x < 0:
        value = -value
    return max(-32768, min(32767, value))


def butterfly(a, b, w):
    _check(a, -32768, 32767)
    _check(b, -32768, 32767)
    _check(w, -16384, 16384)
    br, bi = b
    wr, wi = w
    pr = br*wr - bi*wi
    pi = br*wi + bi*wr
    ar, ai = a[0]*16384, a[1]*16384
    u = quantize(ar + pr), quantize(ai + pi)
    v = quantize(ar - pr), quantize(ai - pi)
    return u, v


def _samples(samples):
    frame = list(samples)
    if len(frame) != N:
        raise ValueError("exactly 64 samples required")
    for pair in frame:
        _check(pair, -32768, 32767)
    return frame


def _transform(samples, sign):
    data = [samples[reverse6(i)] for i in range(64)]
    for size in (2, 4, 8, 16, 32, 64):
        half = size // 2
        for base in range(0, 64, size):
            for r in range(half):
                i, j = base + r, base + r + half
                w = twiddle(sign * r * (64 // size))
                data[i], data[j] = butterfly(data[i], data[j], w)
    return data


def fft64(samples):
    return _transform(_samples(samples), 1)


def wrong_sign(samples):
    """Negative control: conjugate every rotation, retaining the 1/64 scale."""
    return _transform(_samples(samples), -1)


def dft(samples):
    """Independent direct complex DFT, with neither twiddle table nor stage rounding."""
    frame = [complex(*v) for v in _samples(samples)]
    result = []
    for k in range(N):
        terms = []
        for n, z in enumerate(frame):
            angle = 2*pi*k*n/N
            terms.append(z * complex(cos(angle), -sin(angle)))
        result.append(complex(fsum(t.real for t in terms),
                              fsum(t.imag for t in terms)) / N)
    return result


def adc(code):
    if type(code) is not int or not -2048 <= code <= 2047:
        raise ValueError("signed 12-bit code")
    return code * 16, 0


def tone(k, peak=1024):
    """Real sine. Round to converter codes before scaling into FFT units."""
    return [adc(nearest(peak*sin(2*pi*k*n/N))) for n in range(N)]


def main():
    impulse = [adc(1024)] + [adc(0)]*63
    dc = [adc(128)]*64
    if fft64(impulse) != [(256, 0)]*64:
        raise AssertionError("impulse")
    if fft64(dc) != [(2048, 0)] + [(0, 0)]*63:
        raise AssertionError("DC")
    samples = tone(5)
    exact, actual, bad = dft(samples), fft64(samples), wrong_sign(samples)
    for k in (0, 5, 59):
        print(k, "Hz", k*RATE/N, "DFT", exact[k], "FFT", actual[k], "fault", bad[k])
    if actual[5][1] >= 0 or bad[5][1] <= 0:
        raise AssertionError("rotation sign")
    print("maximum complex error",
          max(abs(complex(*v)-r) for v, r in zip(actual, exact, strict=True)))
    print("W8", twiddle(8), "butterfly", butterfly((1000, -500), (800, 400), twiddle(8)))


if __name__ == "__main__":
    main()
