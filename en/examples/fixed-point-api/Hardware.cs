using CSharpHDL;
using BookWidths;

namespace Book.FixedArithmetic;

[Module]
public sealed class Tiny {
    public Input<SignedBits<W3>> Left, Right;
    public Output<SignedBits<W3>> SumSat, SumWrap, Even, Zero;

    [Combinational]
    public void Evaluate() {
        Hw.Drive(SumSat, FixedPoint.Add(Hw.Read(Left), Hw.Read(Right), 1,
            FixedPointOverflow.Saturate));
        Hw.Drive(SumWrap, FixedPoint.Add(Hw.Read(Left), Hw.Read(Right), 1,
            FixedPointOverflow.Wrap));
        Hw.Drive(Even, FixedPoint.Multiply(Hw.Read(Left), Hw.Read(Right), 1,
            FixedPointRounding.NearestEven, FixedPointOverflow.Saturate));
        Hw.Drive(Zero, FixedPoint.Multiply(Hw.Read(Left), Hw.Read(Right), 1,
            FixedPointRounding.TowardZero, FixedPointOverflow.Saturate));
    }
}

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable, Stall;
    public Input<SignedBits<W8>> Left, Right;
    public Output<SignedBits<W8>> SumSat, Difference, Product, Registered;
    public Output<SignedBits<W4>> Integer;
    [Initial("00000000")] private Register<SignedBits<W8>> Result;

    [Combinational]
    public void Evaluate() {
        Hw.Drive(SumSat, FixedPoint.Add(Hw.Read(Left), Hw.Read(Right), 3,
            FixedPointOverflow.Saturate));
        Hw.Drive(Difference, FixedPoint.Subtract(Hw.Read(Left), Hw.Read(Right), 3,
            FixedPointOverflow.Wrap));
        Hw.Drive(Product, FixedPoint.Multiply(Hw.Read(Left), Hw.Read(Right), 3,
            FixedPointRounding.NearestEven, FixedPointOverflow.Saturate));
        Hw.Drive(Integer, FixedPoint.ConvertSigned<W4, W8>(Hw.Read(Left), 3, 0,
            FixedPointRounding.NearestEven, FixedPointOverflow.Saturate));
        Hw.Drive(Registered, Hw.Q(Result));
    }

    [Clocked(nameof(Clock))]
    public void Capture() {
        if (Hw.Is1(Hw.Read(Reset))) {
            Hw.Next(Result, Hw.AsSigned(Hw.U<W8>(0)));
        } else if (Hw.Is1(Hw.Read(Enable) & ~Hw.Read(Stall))) {
            Hw.Next(Result, FixedPoint.Multiply(Hw.Read(Left), Hw.Read(Right), 3,
                FixedPointRounding.NearestEven, FixedPointOverflow.Saturate));
        }
    }
}
