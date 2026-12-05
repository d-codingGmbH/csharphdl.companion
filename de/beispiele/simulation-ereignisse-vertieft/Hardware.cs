using CSharpHDL;
using BookWidths;

namespace Book.EX057;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable;
    [Initial("0")] public Register<Logic4> P;
    [Initial("0")] public Register<Logic4> Q;
    public Signal<Logic4> Y;
    public Output<Logic4> Z;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(P, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            Logic4.One, Hw.Q(P))));
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            Hw.Q(P), Hw.Q(Q))));
    }

    [Combinational] public void First() => Hw.Drive(Y, Hw.Q(P) ^ Hw.Q(Q));

    [Combinational] public void Second() => Hw.Drive(Z, ~Hw.Read(Y));
}
