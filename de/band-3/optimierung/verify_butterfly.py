from itertools import product
import fft64

INPUTS = ("Ar", "Ai", "Br", "Bi", "Wr", "Wi")
OUTPUTS = ("Ur", "Ui", "Vr", "Vi")
# First quadrant of 16384*cos(2*pi*k/64), including both endpoints.
COS = (16384, 16305, 16069, 15679, 15137, 14449, 13623, 12665, 11585,
       10394, 9102, 7723, 6270, 4756, 3196, 1606, 0)


def rotation(k):
    def cosine(i):
        j = i % 64
        if j > 32:
            j = 64 - j
        return COS[j] if j <= 16 else -COS[32-j]

    # cos(theta + pi/2) is the negative sine.
    return cosine(k), cosine(k + 16)


def quantize(value):
    """Floor and positive remainder. At a negative tie keep the lower integer."""
    q, remainder = divmod(value, 32768)
    if remainder > 16384 or (remainder == 16384 and value > 0):
        q += 1
    return min(32767, max(-32768, q))


def reference(a, b, w):
    """Three products with unbounded Python integers, unlike the four in RTL."""
    if any(type(x) is not int or not -32768 <= x <= 32767 for x in (*a, *b)):
        raise ValueError("signed 16-bit components required")
    if any(type(x) is not int or abs(x) > 16384 for x in w):
        raise ValueError("rotation component outside contract")
    ar, ai = a
    br, bi = b
    wr, wi = w
    rr, ii = br * wr, bi * wi
    real = rr - ii
    imag = (br + bi) * (wr + wi) - rr - ii
    return tuple((quantize(16384 * ar + s * real), quantize(16384 * ai + s * imag))
                 for s in (1, -1))


def operation(a, b, k):
    w = rotation(k)
    u, v = reference(a, b, w)
    if w != fft64.twiddle(k) or (u, v) != fft64.butterfly(a, b, w):
        raise ValueError("reference mismatch", a, b, k)
    words = (*a, *b, *w, *u, *v)
    row = {name: format(x & 65535, "016b")
           for name, x in zip(INPUTS + OUTPUTS, words, strict=True)}
    return row, u, v


def schedule(samples):
    """Split even and odd indices recursively. Record the six layers in order."""
    levels = [[] for _ in range(6)]

    def transform(frame):
        if len(frame) == 1:
            return frame
        even = transform(frame[::2])
        odd = transform(frame[1::2])
        top, bottom = [], []
        for i, (a, b) in enumerate(zip(even, odd, strict=True)):
            row, u, v = operation(a, b, i * (64 // len(frame)))
            levels[len(frame).bit_length() - 2].append(row)
            top.append(u)
            bottom.append(v)
        return top + bottom

    if len(samples) != 64:
        raise ValueError("expected 64 samples")
    spectrum = transform(list(samples))
    if spectrum != fft64.fft64(samples) or any(len(level) != 32 for level in levels):
        raise ValueError("FFT schedule or output mismatch")
    return [row for level in levels for row in level]


def vectors():
    rows = schedule(fft64.tone(5))
    for k in range(64):
        rows.append(operation((1000, -500), (800, 400), k)[0])
    for ar, ai, br, bi in product((-32768, 32767), repeat=4):
        for k in range(0, 64, 8):
            rows.append(operation((ar, ai), (br, bi), k)[0])
    # Positive and negative real numerators of magnitude 16383, 16384, 16385.
    for b, k in (((123, -228), 5), ((1, 0), 0), ((-396, 743), 5)):
        rows.append(operation((0, 0), b, k)[0])
    rows.append(operation((3, -3), (2, 2), 16)[0])
    return rows


def signed(word):
    value = int(word, 2)
    return value - 65536 if value >= 32768 else value


def check(rows, actual):
    if len(actual) != len(rows) or len(rows) != 192 + 64 + 128 + 4:
        raise ValueError("incomplete trace")
    for i, (expected, observed) in enumerate(zip(rows, actual)):
        if expected != observed:
            raise ValueError("pin mismatch at vector", i, observed, expected)
    # The last layer supplies bins 0..31 on U and 32..63 on V.
    bins = [(signed(row[side + "r"]), signed(row[side + "i"]))
            for side in "UV" for row in actual[160:192]]
    if bins != fft64.fft64(fft64.tone(5)):
        raise ValueError("reconstructed spectrum")
    return dict(samples=len(rows), fftOperations=192, phases=64, corners=128,
                rounding=4, bin5=list(bins[5]), bin59=list(bins[59]),
                trace=sha256(json.dumps(actual, sort_keys=True).encode()).hexdigest())
