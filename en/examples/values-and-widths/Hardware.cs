using CSharpHDL;
using BookWidths;

namespace Book.EX040;

[Module]
public sealed class Hardware {
    public Input<Bits<W4>> A, B;
    public Input<Bits<W8>> E;
    public Output<Bits<W4>> Low;
    public Output<Logic4> UnsignedLess, SignedLess;
    public Output<Bits<W8>> UnsignedA;
    public Output<SignedBits<W8>> SignedA;
    public Output<Bits<W4>> Wrapped, Difference;
    public Output<SignedBits<W5>> WideDifference;
    public Output<Bits<W9>> ExtendedSum;

    [Combinational]
    public void Evaluate() {
        var a = Hw.Read(A);
        var b = Hw.Read(B);
        Hw.Drive(Low, Hw.To<W4>.Truncate(Hw.Read(E)));
        Hw.Drive(UnsignedLess, Hw.UnsignedLessThan(a, b));
        Hw.Drive(SignedLess, Hw.SignedLessThan(Hw.AsSigned(a), Hw.AsSigned(b)));
        Hw.Drive(Difference, Hw.Subtract(a, b));
        Hw.Drive(WideDifference, Hw.To<W5>.SignExtend(Hw.AsSigned(a)) -
            Hw.To<W5>.SignExtend(Hw.AsSigned(b)));
        Hw.Drive(UnsignedA, Hw.To<W8>.ZeroExtend(a));
        Hw.Drive(SignedA, Hw.To<W8>.SignExtend(Hw.AsSigned(a)));
        Hw.Drive(Wrapped, a + b);
        Hw.Drive(ExtendedSum, Hw.To<W9>.ZeroExtend(a) + Hw.To<W9>.ZeroExtend(b));
    }
}
