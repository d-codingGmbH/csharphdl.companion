# EX-006 · Expected values for combinational logic

The contract uses binary values. `select` is two bits wide. `d0` through `d3`, `a`, `b`, `y` and `onehot` are four bits each, and `sum` is five bits wide. The operands `a` and `b` are unsigned. The leftmost position in `onehot` is bit 3 and the rightmost is bit 0. X and Z lie outside this example. The pseudocode describes the function and `Hardware.cs` implements it in C# HDL.

Let k be the unsigned value of `select`. The multiplexer must output the selected word `dk`, and the decoder must set exactly bit k. These requirements give the following table independently of either listing.

| select | k | y | onehot |
| --- | ---: | --- | --- |
| 00 | 0 | d0 | 0001 |
| 01 | 1 | d1 | 0010 |
| 10 | 2 | d2 | 0100 |
| 11 | 3 | d3 | 1000 |

For `d0=0011`, `d1=1000`, `d2=0101`, `d3=1110`, the respective values of `y` must be `0011`, `1000`, `0101` and `1110`. Two equal data words could hide an incorrect selection. These values follow from the specification and can be used as independent simulation expectations.

The adder must return the exact unsigned mathematical sum. Five bits suffice for the largest possible result, 15 + 15 = 30.

| a | b | Calculation | sum |
| --- | --- | --- | --- |
| 0000 | 0000 | 0 + 0 = 0 | 00000 |
| 0110 | 0011 | 6 + 3 = 9 | 01001 |
| 1001 | 0111 | 9 + 7 = 16 | 10000 |
| 1111 | 1111 | 15 + 15 = 30 | 11110 |

An adder that retains only four result bits gives `0000` for 9 + 7. The required result is `10000`. Four result bits alone lose the carry and cannot represent the full sum.

For each check, record the configuration and tool version, source, input cases, observation condition and actual results. State whether the cases cover every combination or selected boundaries. The table specifies the binary function. Operator and API semantics belong to the hardware implementation. Synthesis, X/Z behavior, glitches and physical delays require separate checks.

`python3 check.py` tests the multiplexer and decoder for all 262,144 combinations of the selector and four data words. Separately, it compares a bit-by-bit adder with the mathematical sum for all 256 operand pairs. `python3 check.py --inject-fault` deliberately drops the carry. The check for 9 + 7 must report the mismatch and exit with code 1. These runs exercise independent Python host models. The C# HDL module has its own native check.
