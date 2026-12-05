#!/usr/bin/env python3
"""EX-030 exact ideal sample/quantization teaching model, not an analog solver."""
import argparse
from fractions import Fraction as F

STEP = F(1, 8)  # volts per code
VALUES = (F(-1, 8), F(0), F(1, 16), F(3, 16), F(7, 16), F(7, 8),
          F(15, 16), F(1), F(9, 8), F(1, 32))
# Independent hand-derived rows: sampled V, code, clamped, quantization component,
# clipping component, total error. Errors are reconstructed-minus-input volts.
EXPECTED = (
    (F(-1, 8), 0, True, F(0), F(1, 8), F(1, 8)),
    (F(0), 0, False, F(0), F(0), F(0)),
    (F(1, 16), 1, False, F(1, 16), F(0), F(1, 16)),
    (F(3, 16), 2, False, F(1, 16), F(0), F(1, 16)),
    (F(7, 16), 4, False, F(1, 16), F(0), F(1, 16)),
    (F(7, 8), 7, False, F(0), F(0), F(0)),
    (F(15, 16), 7, True, F(1, 16), F(-1, 8), F(-1, 16)),
    (F(1), 7, True, F(0), F(-1, 8), F(-1, 8)),
    (F(9, 8), 7, True, F(0), F(-1, 4), F(-1, 4)),
    (F(1, 32), 0, False, F(-1, 32), F(0), F(-1, 32)),
)


def waveform(time_ns):
    """Constant VALUES[k] for k <= t < k+1, k=0..8; VALUES[9] for t>=9."""
    if time_ns < 0:
        raise ValueError("waveform is specified only for nonnegative time")
    return VALUES[min(time_ns.numerator // time_ns.denominator, 9)]


def quantize(voltage, defect):
    scaled = voltage / STEP
    # A Python integer floor works consistently for negative rational inputs.
    rounded = scaled if defect == "rounding" else scaled + F(1, 2)
    unbounded = rounded.numerator // rounded.denominator
    code = unbounded if defect == "saturation" else min(7, max(0, unbounded))
    quantization = unbounded * STEP - voltage
    clipping = (code - unbounded) * STEP
    return voltage, code, code != unbounded, quantization, clipping, quantization + clipping


def sample(time_ns, defect):
    effective_time = time_ns + (1 if defect == "sample-time" else 0)
    return quantize(waveform(effective_time), defect)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", choices=("rounding", "saturation", "sample-time"))
    args = parser.parse_args()
    valid = True
    for t, expected in enumerate(EXPECTED):
        result = sample(F(t), args.fault)
        if result != expected:
            print(f"FAIL: t={t} ns got {result!r}, expected {expected!r}")
            valid = False
        if not result[2] and abs(result[3]) > STEP / 2:
            print(f"FAIL: t={t} ns unsaturated quantization error exceeds half an LSB")
            valid = False
        print(f"t={t} ns V={result[0]} code={result[1]} "
              f"clamped={int(result[2])} quant={result[3]} V "
              f"clip={result[4]} V total={result[5]} V")
    # Neighbor checks around the lower saturation and two code thresholds.
    boundaries = (
        (F(-65, 1024), 0, True), (F(-64, 1024), 0, False), (F(-63, 1024), 0, False),
        (F(63, 1024), 0, False), (F(64, 1024), 1, False), (F(65, 1024), 1, False),
        (F(959, 1024), 7, False), (F(960, 1024), 7, True), (F(961, 1024), 7, True),
    )
    for voltage, want_code, want_clamp in boundaries:
        result = quantize(voltage, args.fault)
        if (result[1], result[2]) != (want_code, want_clamp):
            print(f"FAIL: boundary {voltage} V code/clamp {(result[1], result[2])!r} "
                  f"!= {(want_code, want_clamp)!r}")
            valid = False
    if not valid:
        print("FAIL: EX-030 ideal host model differs from expected")
        return 1
    print("PASS: EX-030 exact sample and quantization fixtures; host model only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
