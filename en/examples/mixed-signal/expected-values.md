# EX-030 — Ideal sampling and quantization

This example defines an **ideal unipolar three-bit converter** for studying quantization. The file `adc.pseudo` describes the algorithm in pseudocode. The separate Python host model in `check.py` uses exact rational arithmetic. It evaluates a specified waveform, without an analog circuit solver, HDL simulation or measurements from a physical converter.

## Scale, sampling times and conversion rules

The nominal reference span is 0 to 1 V. The step size is Δ = 1/8 V and the output codes are the integers `0..7`. Ideal reconstruction maps code `c` to `c·Δ`. The largest reconstructed value is therefore 7/8 V, even though the upper reference is 1 V. Other ADCs may use a different transfer characteristic.

The ideal model samples instantaneously at `t = 0, 1, ..., 9 ns`. For each integer `k = 0..8`, the table value applies over `[k, k+1) ns`. From `9 ns` onward the waveform holds its last value. A transition at an integer time therefore belongs to the new interval. The test waveform is undefined at negative times.

First divide the voltage by Δ and round to the nearest integer code. For an exact tie, select the larger integer, using `r = floor(V/Δ + 1/2)`. The same rule applies to negative inputs. It specifies the teaching model's rounding convention. Next clamp `r` to `0..7`. Set the saturation flag exactly when clamping changes the rounded value. At `15/16 V` the input lies halfway between hypothetical codes 7 and 8. Rounding chooses 8 and clamping gives 7. Under this definition even an input within the nominal reference span can set the saturation flag.

All errors use reconstructed voltage minus input voltage.

- Quantization component before clamping, `e_q = r·Δ − V`.
- Saturation component, `e_s = (c − r)·Δ`.
- Total error, `e = e_q + e_s = c·Δ − V`.

For this rounding rule, `|e_q| ≤ Δ/2 = 1/16 V`. Without clipping the total error equals the quantization component and obeys the same bound. With clipping the total error can be larger. At 1 V, `e_q=0` and `e_s=−1/8 V`, giving `e=−1/8 V`. Here the additional error comes from exceeding the largest reconstructible level. The half-LSB bound applies to rounding alone.

## Independently specified expected values

Voltage and error are in volts, time in nanoseconds. All values are exact. `S` indicates saturation.

| t | Input | code | S | e_q | e_s | e |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | −1/8 | 0 | 1 | 0 | +1/8 | +1/8 |
| 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 1/16 | 1 | 0 | +1/16 | 0 | +1/16 |
| 3 | 3/16 | 2 | 0 | +1/16 | 0 | +1/16 |
| 4 | 7/16 | 4 | 0 | +1/16 | 0 | +1/16 |
| 5 | 7/8 | 7 | 0 | 0 | 0 | 0 |
| 6 | 15/16 | 7 | 1 | +1/16 | −1/8 | −1/16 |
| 7 | 1 | 7 | 1 | 0 | −1/8 | −1/8 |
| 8 | 9/8 | 7 | 1 | 0 | −1/4 | −1/4 |
| 9 | 1/32 | 0 | 0 | −1/32 | 0 | −1/32 |

The host check also compares three values near each of the boundaries `−1/16`, `1/16` and `15/16 V`. It tests the boundary itself and values `1/1024 V` above and below it. In particular, `−1/16 V` leaves the saturation flag clear, while `15/16 V` sets it.

## Running the checks and interpreting the result

Use Python 3 and the standard library. Run from the edition root.

```sh
python3 examples/mixed-signal/check.py
python3 examples/mixed-signal/check.py --fault rounding
python3 examples/mixed-signal/check.py --fault saturation
python3 examples/mixed-signal/check.py --fault sample-time
```

The normal run prints `PASS: EX-030 exact sample and quantization fixtures; host model only` and exits with code 0. The `rounding` mutation rounds down and is detected at the tie at `t=2 ns`. The `saturation` mutation omits clamping and is detected at `t=0 ns`. The `sample-time` mutation shifts each sample by exactly 1 ns. At `t=0 ns` both the sampled input and the saturation flag already differ from expectations. Each faulty run exits with code 1. Unknown options give exit code 2.

The waveform is a predefined function. The model omits sampling aperture, jitter, noise, nonlinearity, reference errors, conversion latency and electrical input and output characteristics. The scale and error bounds apply to the stated ideal contract. Studying a physical mixed-signal system requires device data, analog models, appropriate tools and separate verification.
