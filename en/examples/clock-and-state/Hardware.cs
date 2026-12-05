using CSharpHDL;
using BookWidths;

namespace Book.EX036;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable;
    [Initial("000")] public Register<Bits<W3>> Q;
    [Initial("1")] public Register<Logic4> A;
    [Initial("0")] public Register<Logic4> B;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var next = Hw.Mux(Hw.Equal(Hw.Q(Q), Hw.U<W3>(5)), Hw.U<W3>(0),
            Hw.Q(Q) + Hw.U<W3>(1));
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset), Hw.U<W3>(0), Hw.Mux(Hw.Read(Enable),
            next, Hw.Q(Q))));
        Hw.Next(A, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            Hw.Q(B), Hw.Q(A))));
        Hw.Next(B, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            Hw.Q(A), Hw.Q(B))));
    }
}
