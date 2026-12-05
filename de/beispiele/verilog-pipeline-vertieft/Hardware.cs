using CSharpHDL;
using BookWidths;

namespace Book.EX085;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset;
    public Input<Bits<W8>> X;
    public Output<Bits<W8>> Output;
    [Initial("XXXXXXXX")] public Register<Bits<W8>> Q;
    [Initial("XXXXXXXX")] public Register<Bits<W8>> Y;

    [Combinational] public void Observe() => Hw.Drive(Output, Hw.Q(Y));

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0), Hw.Read(X) ^
            Hw.U<W8>(255)));
        Hw.Next(Y, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0), Hw.Q(Q)));
    }
}
