using CSharpHDL;
using BookWidths;

namespace Book.EX178;

[Module]
public sealed class FirA {
    public Input<Logic4> Clock, Reset, Advance, InValid;
    public Input<Bits<W12>> X0, X1, X2, X3, X4, X5, X6, X7;
    public Input<Bits<W12>> X8, X9, X10, X11, X12, X13, X14, X15;
    public Input<Bits<W8>> H0, H1, H2, H3, H4, H5, H6, H7;
    public Input<Bits<W8>> H8, H9, H10, H11, H12, H13, H14, H15;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W12>> Value;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod0;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod1;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod2;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod3;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod4;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod5;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod6;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod7;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod8;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod9;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod10;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod11;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod12;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod13;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod14;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Prod15;
    [Initial("0")]
    public Register<Logic4> Done;
    [Initial("000000000000000000000000")]
    public Register<Bits<W24>> Acc;
    [Initial("0")]
    public Register<Logic4> Complete;
    [Initial("000000000000")]
    public Register<Bits<W12>> Result;
    [Initial("0")]
    public Register<Logic4> Valid;

    [Combinational]
    public void Observe() {
        var run = Hw.Read(Advance) & ~Hw.Read(Reset);
        Hw.Drive(InReady, run);
        Hw.Drive(OutValid, Hw.Q(Valid));
        Hw.Drive(Value, Hw.Q(Result));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var go = Hw.Read(Advance);
        var term0 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X0)), Hw.AsSigned(Hw.Read(H0)));
        Hw.Next(Prod0, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term0), Hw.Q(Prod0))));
        var term1 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X1)), Hw.AsSigned(Hw.Read(H1)));
        Hw.Next(Prod1, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term1), Hw.Q(Prod1))));
        var term2 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X2)), Hw.AsSigned(Hw.Read(H2)));
        Hw.Next(Prod2, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term2), Hw.Q(Prod2))));
        var term3 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X3)), Hw.AsSigned(Hw.Read(H3)));
        Hw.Next(Prod3, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term3), Hw.Q(Prod3))));
        var term4 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X4)), Hw.AsSigned(Hw.Read(H4)));
        Hw.Next(Prod4, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term4), Hw.Q(Prod4))));
        var term5 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X5)), Hw.AsSigned(Hw.Read(H5)));
        Hw.Next(Prod5, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term5), Hw.Q(Prod5))));
        var term6 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X6)), Hw.AsSigned(Hw.Read(H6)));
        Hw.Next(Prod6, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term6), Hw.Q(Prod6))));
        var term7 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X7)), Hw.AsSigned(Hw.Read(H7)));
        Hw.Next(Prod7, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term7), Hw.Q(Prod7))));
        var term8 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X8)), Hw.AsSigned(Hw.Read(H8)));
        Hw.Next(Prod8, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term8), Hw.Q(Prod8))));
        var term9 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X9)), Hw.AsSigned(Hw.Read(H9)));
        Hw.Next(Prod9, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term9), Hw.Q(Prod9))));
        var term10 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X10)), Hw.AsSigned(Hw.Read(H10)));
        Hw.Next(Prod10, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term10), Hw.Q(Prod10))));
        var term11 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X11)), Hw.AsSigned(Hw.Read(H11)));
        Hw.Next(Prod11, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term11), Hw.Q(Prod11))));
        var term12 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X12)), Hw.AsSigned(Hw.Read(H12)));
        Hw.Next(Prod12, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term12), Hw.Q(Prod12))));
        var term13 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X13)), Hw.AsSigned(Hw.Read(H13)));
        Hw.Next(Prod13, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term13), Hw.Q(Prod13))));
        var term14 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X14)), Hw.AsSigned(Hw.Read(H14)));
        Hw.Next(Prod14, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term14), Hw.Q(Prod14))));
        var term15 = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(Hw.Read(X15)), Hw.AsSigned(Hw.Read(H15)));
        Hw.Next(Prod15, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(term15), Hw.Q(Prod15))));
        Hw.Next(Done, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Read(InValid), Hw.Q(Done))));
        var sum = Hw.U<W24>(0);
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod0))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod1))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod2))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod3))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod4))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod5))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod6))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod7))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod8))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod9))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod10))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod11))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod12))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod13))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod14))));
        sum = sum + Hw.AsUnsigned(Hw.To<W24>.SignExtend(
            Hw.AsSigned(Hw.Q(Prod15))));
        Hw.Next(Acc, Hw.Mux(reset, Hw.U<W24>(0),
            Hw.Mux(go, sum, Hw.Q(Acc))));
        Hw.Next(Complete, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(Done), Hw.Q(Complete))));
        var total = Hw.Q(Acc);
        var neg = Hw.SignedLessThan(Hw.AsSigned(total),
            Hw.AsSigned(Hw.U<W24>(0)));
        var bias = Hw.Mux(neg, Hw.U<W24>(31), Hw.U<W24>(32));
        var q = Hw.ArithmeticShiftRight(Hw.AsSigned(total + bias), 6);
        var below = Hw.SignedLessThan(q, Hw.AsSigned(Hw.U<W24>(16775168)));
        var above = Hw.SignedLessThan(Hw.AsSigned(Hw.U<W24>(2047)), q);
        var limited = Hw.Mux(below, Hw.U<W12>(2048),
            Hw.Mux(above, Hw.U<W12>(2047), Hw.To<W12>.Truncate(Hw.AsUnsigned(q))));
        var value = Hw.Mux(Hw.Q(Complete), limited, Hw.Q(Result));
        Hw.Next(Result, Hw.Mux(reset, Hw.U<W12>(0),
            Hw.Mux(go, value, Hw.Q(Result))));
        Hw.Next(Valid, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(Complete), Hw.Q(Valid))));
    }
}
