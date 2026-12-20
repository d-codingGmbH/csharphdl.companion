using CSharpHDL;
using BookWidths;

namespace Book.EX163;

[Module]
public sealed class Parallel {
    public Input<Logic4> Clock, Reset, Halt, InValid, OutReady;
    public Input<Bits<W8>> A, B, X, Y;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W17>> Z;
    [Initial("0")]
    public Register<Logic4> Valid0;
    [Initial("0")]
    public Register<Logic4> Valid1;
    [Initial("0")]
    public Register<Logic4> AddValid;
    [Initial("0")]
    public Register<Logic4> SumValid;
    [Initial("00000000")]
    public Register<Bits<W8>> A0;
    [Initial("00000000")]
    public Register<Bits<W8>> B0;
    [Initial("00000000")]
    public Register<Bits<W8>> X0;
    [Initial("00000000")]
    public Register<Bits<W8>> Y0;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> Ax;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> By;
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
        Hw.Drive(InReady, go);
        Hw.Drive(OutValid, Hw.Q(SumValid));
        Hw.Drive(Z, Hw.Q(Sum));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var go = ~reset & ~Hw.Read(Halt) &
            (~Hw.Q(SumValid) | Hw.Read(OutReady));
        var start = Hw.Read(InReady) & Hw.Read(InValid);
        Hw.Next(A0, Hw.Mux(go, Hw.Read(A), Hw.Q(A0)));
        Hw.Next(B0, Hw.Mux(go, Hw.Read(B), Hw.Q(B0)));
        Hw.Next(X0, Hw.Mux(go, Hw.Read(X), Hw.Q(X0)));
        Hw.Next(Y0, Hw.Mux(go, Hw.Read(Y), Hw.Q(Y0)));
        var ax = Hw.To<W16>.MultiplyFull(Hw.Q(A0), Hw.Q(X0));
        var by = Hw.To<W16>.MultiplyFull(Hw.Q(B0), Hw.Q(Y0));
        Hw.Next(Ax, Hw.Mux(go, ax, Hw.Q(Ax)));
        Hw.Next(By, Hw.Mux(go, by, Hw.Q(By)));

        Hw.Next(Valid0, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, start, Hw.Q(Valid0))));
        Hw.Next(Valid1, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(Valid0), Hw.Q(Valid1))));
        var write = go & Hw.Q(Valid1);
        Hw.Next(P, Hw.Mux(write, Hw.Q(Ax), Hw.Q(P)));
        Hw.Next(Q, Hw.Mux(write, Hw.Q(By), Hw.Q(Q)));
        Hw.Next(AddValid, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(Valid1), Hw.Q(AddValid))));
        Hw.Next(SumValid, Hw.Mux(reset, Logic4.Zero,
            Hw.Mux(go, Hw.Q(AddValid), Hw.Q(SumValid))));
        var z = Hw.To<W17>.ZeroExtend(Hw.Q(P)) +
            Hw.To<W17>.ZeroExtend(Hw.Q(Q));
        Hw.Next(Sum, Hw.Mux(go & Hw.Q(AddValid), z, Hw.Q(Sum)));
    }
}
