using CSharpHDL;
using BookWidths;

namespace Book.EX163;

[Module]
public sealed class Shared {
    public Input<Logic4> Clock, Reset, Halt, InValid, OutReady;
    public Input<Bits<W8>> A, B, X, Y;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W17>> Z;
    [Initial("0")]
    public Register<Logic4> Second;
    [Initial("0")]
    public Register<Logic4> Valid0;
    [Initial("0")]
    public Register<Logic4> Tag0;
    [Initial("0")]
    public Register<Logic4> Valid1;
    [Initial("0")]
    public Register<Logic4> Tag1;
    [Initial("0")]
    public Register<Logic4> AddValid;
    [Initial("0")]
    public Register<Logic4> SumValid;
    [Initial("00000000")]
    public Register<Bits<W8>> SavedB;
    [Initial("00000000")]
    public Register<Bits<W8>> SavedY;
    [Initial("00000000")]
    public Register<Bits<W8>> Left;
    [Initial("00000000")]
    public Register<Bits<W8>> Right;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> Product;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> P;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> Q;
    [Initial("00000000000000000")]
    public Register<Bits<W17>> Sum;

    [Combinational]
    public void Observe() {
        var run = ~Hw.Read(Reset) & ~Hw.Read(Halt);
        var go = run & (~Hw.Q(SumValid) | Hw.Read(OutReady));
        Hw.Drive(InReady, go & ~Hw.Q(Second));
        Hw.Drive(OutValid, Hw.Q(SumValid));
        Hw.Drive(Z, Hw.Q(Sum));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var go = ~reset & ~Hw.Read(Halt) &
            (~Hw.Q(SumValid) | Hw.Read(OutReady));
        var start = Hw.Read(InReady) & Hw.Read(InValid);
        var second = Hw.Q(Second);
        Hw.Next(Second, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, start, second)));
        Hw.Next(SavedB, Hw.Mux(start, Hw.Read(B), Hw.Q(SavedB)));
        Hw.Next(SavedY, Hw.Mux(start, Hw.Read(Y), Hw.Q(SavedY)));

        var left = Hw.Mux(second, Hw.Q(SavedB), Hw.Read(A));
        var right = Hw.Mux(second, Hw.Q(SavedY), Hw.Read(X));
        Hw.Next(Left, Hw.Mux(go, left, Hw.Q(Left)));
        Hw.Next(Right, Hw.Mux(go, right, Hw.Q(Right)));
        var xy = Hw.To<W16>.MultiplyFull(Hw.Q(Left), Hw.Q(Right));
        Hw.Next(Product, Hw.Mux(go, xy, Hw.Q(Product)));

        Hw.Next(Valid0, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, start | second, Hw.Q(Valid0))));
        Hw.Next(Tag0, Hw.Mux(go, second, Hw.Q(Tag0)));
        Hw.Next(Valid1, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(Valid0), Hw.Q(Valid1))));
        Hw.Next(Tag1, Hw.Mux(go, Hw.Q(Tag0), Hw.Q(Tag1)));

        var putP = Hw.Q(Valid1) & ~Hw.Q(Tag1);
        var putQ = Hw.Q(Valid1) & Hw.Q(Tag1);
        Hw.Next(P, Hw.Mux(go & putP, Hw.Q(Product), Hw.Q(P)));
        Hw.Next(Q, Hw.Mux(go & putQ, Hw.Q(Product), Hw.Q(Q)));
        Hw.Next(AddValid, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, putQ, Hw.Q(AddValid))));
        Hw.Next(SumValid, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(AddValid), Hw.Q(SumValid))));
        var z = Hw.To<W17>.ZeroExtend(Hw.Q(P)) +
            Hw.To<W17>.ZeroExtend(Hw.Q(Q));
        Hw.Next(Sum, Hw.Mux(go & Hw.Q(AddValid), z, Hw.Q(Sum)));
    }
}
