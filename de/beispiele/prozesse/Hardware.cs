using CSharpHDL;
using BookWidths;

namespace Book.EX005;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable;
    [Initial("0")] public Register<Logic4> A;
    [Initial("1")] public Register<Logic4> B;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(A, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            Hw.Q(B), Hw.Q(A))));
        Hw.Next(B, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Enable),
            Hw.Q(A), Hw.Q(B))));
    }
}
