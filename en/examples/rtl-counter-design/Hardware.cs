using CSharpHDL;
using BookWidths;

namespace Book.EX046;

[Module]
public sealed class Hardware {
    public const int Modulus = 6;
    public Input<Logic4> Clock, Reset, Enable;
    [Initial("000")] public Register<Bits<W3>> Q;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var legal = Logic4.Zero;
        for (int i = 0; i < Modulus; i += 1)
            legal = Hw.Or(legal, Hw.Equal(Hw.Q(Q), Hw.U<W3>((ulong)i)));
        var increment = Hw.Mux(Hw.Equal(Hw.Q(Q), Hw.U<W3>(Modulus - 1)), Hw.U<W3>(0),
            Hw.Q(Q) + Hw.U<W3>(1));
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset) | ~legal, Hw.U<W3>(0),
            Hw.Mux(Hw.Read(Enable), increment, Hw.Q(Q))));
    }
}
