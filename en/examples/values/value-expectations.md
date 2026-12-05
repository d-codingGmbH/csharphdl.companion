# EX-004 · Independently derived expected values

These values follow from the mathematical assumptions in the book. They apply to binary patterns with the interpretations given below. `values.pseudo` describes the operations. In `Hardware.cs`, the types, operators and conversions express the hardware implementation. The calculations here provide independent expectations for comparing results.

- Unsigned `1101` is 13. Zero extension gives `00001101`, still 13.
- As a four-bit two’s complement number, `1101` is −3. Extending the sign bit gives `11111101`, still −3.
- In four-bit two’s complement, `0111` is 7 and `0011` is 3. Their mathematical sum, 10, is outside the range −8 to 7. Its four low bits are `1010`, or −6 in four-bit two’s complement. This is signed overflow.
- The four low bits of `00011101` are `1101`, which is 13 unsigned or −3 in two’s complement. The original interpretation does not affect which bits survive truncation. The interpretation of the resulting bits determines their numeric value.
- The four-bit words `1111` and `0001` are 15 and 1 unsigned, so the first is greater. In two’s complement they are −1 and 1, so the first is smaller.

To use these expectations in a test, identify the API and value semantics, the source revision, the cases executed and the intended failure case. The hand calculations alone do not measure simulator behavior, synthesis results or physical timing.
