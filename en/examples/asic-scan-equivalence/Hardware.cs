using CSharpHDL;
using BookWidths;

namespace Book.EX080;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, ScanEnable, ScanIn, D0, D1;
    [Initial("0")] public Register<Logic4> Q0;
    [Initial("0")] public Register<Logic4> Q1;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Q0, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(ScanEnable),
            Hw.Read(ScanIn), Hw.Read(D0))));
        Hw.Next(Q1, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(ScanEnable),
            Hw.Q(Q0), Hw.Read(D1))));
    }
}
