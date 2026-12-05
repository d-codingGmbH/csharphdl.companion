using CSharpHDL;
using BookWidths;

namespace Book.FixedPoint;

// Exact EX-035 relation, combinational binary profile; no divider intrinsic.
[Module]
public sealed class Hardware {
    public Input<Bits<W10>> ADC;
    public Output<SignedBits<W16>> Raw;
    public Output<Bits<W10>> Remainder;

    [Combinational]
    public void Convert() {
        var a = Hw.To<W32>.ZeroExtend(Hw.Read(ADC));
        var scaled = Hw.ShiftLeft(a, 10) + Hw.ShiftLeft(a, 5);
        // Two's-complement subtraction of 163680, with explicit 32-bit width.
        var n = scaled + Hw.U<W32>(4294803616);
        var negative = ~Hw.Equal(n & Hw.U<W32>(0x80000000), Hw.U<W32>(0));
        var magnitude = Hw.Mux(negative, ~n + Hw.U<W32>(1), n);
        var quotient = Hw.U<W32>(0);
        var remainder = Hw.U<W32>(0);
        // Magnitude is at most 916608: exactly twenty restoring steps suffice.
        for (int bit = 19; bit > -1; bit -= 1) {
            var incoming = Hw.And(Hw.LogicalShiftRight(magnitude, bit), Hw.U<W32>(1));
            remainder = Hw.Or(Hw.ShiftLeft(remainder, 1), incoming);
            var difference = Hw.Add(remainder, Hw.U<W32>(4294966273));
            var fits = Hw.Equal(Hw.And(difference, Hw.U<W32>(0x80000000)), Hw.U<W32>(0));
            remainder = Hw.Mux(fits, difference, remainder);
            quotient = Hw.Or(Hw.ShiftLeft(quotient, 1), Hw.Mux(fits, Hw.U<W32>(1),
                Hw.U<W32>(0)));
        }
        var twice = Hw.ShiftLeft(remainder, 1);
        var equal = Hw.Equal(twice, Hw.U<W32>(1023));
        var difference2 = twice + Hw.U<W32>(4294966273);
        var greater = ~equal & Hw.Equal(difference2 &
            Hw.U<W32>(0x80000000), Hw.U<W32>(0));
        var odd = ~Hw.Equal(quotient & Hw.U<W32>(1), Hw.U<W32>(0));
        var up = greater | equal & odd;
        var rounded = quotient + Hw.Mux(up, Hw.U<W32>(1), Hw.U<W32>(0));
        var signed = Hw.Mux(negative, ~rounded + Hw.U<W32>(1), rounded);
        Hw.Drive(Raw, Hw.AsSigned(Hw.To<W16>.Truncate(signed)));
        Hw.Drive(Remainder, Hw.To<W10>.Truncate(remainder));
    }
}
