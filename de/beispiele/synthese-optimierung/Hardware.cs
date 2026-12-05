using CSharpHDL;
using BookWidths;

namespace Book.EX071;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable;
    public Input<Bits<W2>> D;
    [Initial("00")] public Register<Bits<W2>> Q;
    [Initial("0")] public Register<Logic4> H;
    public Output<Bits<W2>> Original, Optimized;

    [Combinational]
    public void Observe() {
        Hw.Drive(Original, Hw.Q(Q) ^ Hw.Mux(Hw.Q(H), Hw.U<W2>(0), Hw.U<W2>(0)));
        Hw.Drive(Optimized, Hw.Q(Q));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), Hw.Mux(Hw.Read(Enable),
            Hw.Read(D), Hw.Q(Q))));
        Hw.Next(H, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            ~Hw.Q(H), Hw.Q(H))));
    }
}
