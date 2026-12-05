using CSharpHDL;
using BookWidths;

namespace Book.EX108;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, InValid;
    public Input<Bits<W4>> X;
    [Initial("0000")] public Register<Bits<W4>> Q;
    [Initial("0000")] public Register<Bits<W4>> Y;
    [Initial("0")] public Register<Logic4> Vq;
    [Initial("0")] public Register<Logic4> Vy;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Vq, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Read(InValid)));
        Hw.Next(Vy, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Q(Vq)));
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset), Hw.U<W4>(0), Hw.Mux(Hw.Read(InValid),
            Hw.Read(X) + Hw.U<W4>(3), Hw.Q(Q))));
        Hw.Next(Y, Hw.Mux(Hw.Read(Reset), Hw.U<W4>(0), Hw.Mux(Hw.Q(Vq),
            Hw.Q(Q) ^ Hw.U<W4>(15), Hw.Q(Y))));
    }
}
