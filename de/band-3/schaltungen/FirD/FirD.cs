using CSharpHDL;
using BookWidths;

namespace Book.EX178;

[Module]
public sealed class FirD {
    public Input<Logic4> Clock, Reset, Advance, InValid;
    public Input<Bits<W12>> X0, X1, X2, X3, X4, X5, X6, X7;
    public Input<Bits<W12>> X8, X9, X10, X11, X12, X13, X14, X15;
    public Input<Bits<W8>> H0, H1, H2, H3, H4, H5, H6, H7;
    public Input<Bits<W8>> H8, H9, H10, H11, H12, H13, H14, H15;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W12>> Value;
    [Initial("0000")]
    public Register<Bits<W4>> Phase;
    [Initial("00000000000000000000")]
    public Register<Bits<W20>> Product;
    [Initial("0")]
    public Register<Logic4> NewSum;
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
        Hw.Drive(InReady, run & Hw.Equal(Hw.Q(Phase), Hw.U<W4>(0)));
        Hw.Drive(OutValid, Hw.Q(Valid));
        Hw.Drive(Value, Hw.Q(Result));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var go = Hw.Read(Advance);
        var phase = Hw.Q(Phase);
        var first = Hw.Equal(phase, Hw.U<W4>(0));
        var last = Hw.Equal(phase, Hw.U<W4>(15));
        var enable = ~first | Hw.Read(InValid);
        var index = Hw.Mux(enable, phase + Hw.U<W4>(1), phase);
        Hw.Next(Phase, Hw.Mux(reset, Hw.U<W4>(0),
            Hw.Mux(go, index, Hw.Q(Phase))));
        var left = Hw.Read(X0);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(1)),
            Hw.Read(X1), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(2)),
            Hw.Read(X2), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(3)),
            Hw.Read(X3), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(4)),
            Hw.Read(X4), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(5)),
            Hw.Read(X5), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(6)),
            Hw.Read(X6), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(7)),
            Hw.Read(X7), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(8)),
            Hw.Read(X8), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(9)),
            Hw.Read(X9), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(10)),
            Hw.Read(X10), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(11)),
            Hw.Read(X11), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(12)),
            Hw.Read(X12), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(13)),
            Hw.Read(X13), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(14)),
            Hw.Read(X14), left);
        left = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(15)),
            Hw.Read(X15), left);
        var weight = Hw.Read(H0);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(1)),
            Hw.Read(H1), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(2)),
            Hw.Read(H2), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(3)),
            Hw.Read(H3), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(4)),
            Hw.Read(H4), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(5)),
            Hw.Read(H5), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(6)),
            Hw.Read(H6), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(7)),
            Hw.Read(H7), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(8)),
            Hw.Read(H8), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(9)),
            Hw.Read(H9), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(10)),
            Hw.Read(H10), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(11)),
            Hw.Read(H11), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(12)),
            Hw.Read(H12), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(13)),
            Hw.Read(H13), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(14)),
            Hw.Read(H14), weight);
        weight = Hw.Mux(Hw.Equal(phase, Hw.U<W4>(15)),
            Hw.Read(H15), weight);
        var product = Hw.To<W20>.MultiplyFull(
            Hw.AsSigned(left), Hw.AsSigned(weight));
        Hw.Next(Product, Hw.Mux(reset, Hw.U<W20>(0),
            Hw.Mux(go, Hw.AsUnsigned(product), Hw.Q(Product))));
        Hw.Next(NewSum, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, first, Hw.Q(NewSum))));
        Hw.Next(Done, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, last, Hw.Q(Done))));
        var old = Hw.Mux(Hw.Q(NewSum), Hw.U<W24>(0), Hw.Q(Acc));
        var term = Hw.To<W24>.SignExtend(Hw.AsSigned(Hw.Q(Product)));
        var sum = old + Hw.AsUnsigned(term);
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
