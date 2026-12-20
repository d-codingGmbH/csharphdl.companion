using CSharpHDL;
using BookWidths;

namespace Book.EX157;

[Module]
public sealed class Bypass {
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
        Hw.Drive(InReady, ~p);
        Hw.Drive(OutValid, p | Hw.Read(InValid));
        Hw.Drive(Value, Hw.Mux(p, Hw.Q(Saved), Hw.Read(Data)));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var p = Hw.Q(Full);
        var v = Hw.Read(InValid);
        var r = Hw.Read(OutReady);
        var take = ~p & v & ~r;
        var keep = (p | v) & ~r;
        Hw.Next(Full, Hw.Mux(Hw.Read(Reset), Logic4.Zero, keep));
        Hw.Next(Saved, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0),
            Hw.Mux(take, Hw.Read(Data), Hw.Q(Saved))));
    }
}
