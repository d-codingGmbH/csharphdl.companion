using CSharpHDL;
using BookWidths;

namespace Book.EX065;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Valid, X, Ready;
    [Initial("0")] public Register<Logic4> P;
    [Initial("0")] public Register<Logic4> B;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var stalled = Hw.Q(P) & ~Hw.Read(Ready);
        Hw.Next(P, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(stalled, Hw.Q(P),
            Hw.Read(Valid))));
        Hw.Next(B, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(stalled, Hw.Q(B),
            Hw.Mux(Hw.Read(Valid), ~Hw.Read(X), Logic4.Zero))));
    }
}
