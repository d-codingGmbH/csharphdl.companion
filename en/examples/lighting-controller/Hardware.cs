using CSharpHDL;
using BookWidths;

namespace Book.EX032;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Press, Dark;
    [Initial("00")] public Register<Bits<W2>> Mode;
    public Output<Logic4> Light;

    [Combinational]
    public void Observe() => Hw.Drive(Light, Hw.Mux(Hw.Equal(Hw.Q(Mode), Hw.U<W2>(0)),
        Hw.Read(Dark), Hw.Mux(Hw.Equal(Hw.Q(Mode), Hw.U<W2>(1)), Logic4.One,
        Logic4.Zero)));

    [Clocked(nameof(Clock))]
    public void Tick() {
        var q = Hw.Q(Mode);
        var next = Hw.Mux(Hw.Equal(q, Hw.U<W2>(2)), Hw.U<W2>(0), q + Hw.U<W2>(1));
        Hw.Next(Mode,
            Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), Hw.Mux(Hw.Read(Press), next, q)));
    }
}
