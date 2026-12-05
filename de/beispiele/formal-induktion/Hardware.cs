using CSharpHDL;
using BookWidths;

namespace Book.EX066;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, U;
    [Initial("0")] public Register<Logic4> X;
    [Initial("0")] public Register<Logic4> Y;
    [Initial("0")] public Register<Logic4> Z;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var equal = Hw.Equal(Hw.Q(X), Hw.Q(Y));
        Hw.Next(X, Hw.Mux(equal, Hw.Read(U), Logic4.One));
        Hw.Next(Y, Hw.Mux(equal, Hw.Read(U), Logic4.Zero));
        Hw.Next(Z, Logic4.Zero);
    }
}
