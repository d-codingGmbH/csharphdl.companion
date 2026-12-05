using CSharpHDL;
using BookWidths;

namespace Book.EX007;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable;
    [Initial("000")] public Register<Bits<W3>> Count;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var q = Hw.Q(Count);
        var invalid = Hw.Equal(q, Hw.U<W3>(6)) | Hw.Equal(q, Hw.U<W3>(7));
        var increment = Hw.Mux(Hw.Equal(q, Hw.U<W3>(5)), Hw.U<W3>(0),
            q + Hw.U<W3>(1));
        Hw.Next(Count, Hw.Mux(Hw.Read(Reset) | invalid, Hw.U<W3>(0),
            Hw.Mux(Hw.Read(Enable), increment, q)));
    }
}
