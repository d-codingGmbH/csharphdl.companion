using CSharpHDL;
using BookWidths;

namespace Book.EX157;

[Module]
public sealed class Registered {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> Data;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W8>> Value;
    [Initial("0")]
    public Register<Logic4> Full;
    [Initial("00000000")]
    public Register<Bits<W8>> Saved;

    [Combinational]
    public void Observe() {
        var p = Hw.Q(Full);
        Hw.Drive(InReady, ~p | Hw.Read(OutReady));
        Hw.Drive(OutValid, p);
        Hw.Drive(Value, Hw.Q(Saved));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var p = Hw.Q(Full);
        var v = Hw.Read(InValid);
        var r = Hw.Read(OutReady);
        var take = (~p | r) & v;
        var keep = (p & ~r) | v;
        Hw.Next(Full, Hw.Mux(Hw.Read(Reset), Logic4.Zero, keep));
        Hw.Next(Saved, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0),
            Hw.Mux(take, Hw.Read(Data), Hw.Q(Saved))));
    }
}
