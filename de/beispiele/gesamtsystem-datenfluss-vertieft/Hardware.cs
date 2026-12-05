using CSharpHDL;
using BookWidths;

namespace Book.EX101;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> InData;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W8>> OutData;
    [Initial("00")] public Register<Bits<W2>> Count;
    [Initial("00000000")] public Register<Bits<W8>> First;
    [Initial("00000000")] public Register<Bits<W8>> Second;

    [Combinational]
    public void Observe() {
        Hw.Drive(OutValid, ~Hw.Equal(Hw.Q(Count), Hw.U<W2>(0)));
        Hw.Drive(InReady, ~Hw.Equal(Hw.Q(Count), Hw.U<W2>(2)) |
            Hw.Read(OutReady));
        Hw.Drive(OutData, Hw.Q(First));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var take = Hw.Read(InValid) & Hw.Read(InReady);
        var pop = Hw.Read(OutValid) & Hw.Read(OutReady);
        var data = Hw.Read(InData) ^ Hw.U<W8>(255);
        Hw.Next(Count, Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), Hw.Q(Count) +
            Hw.Mux(take, Hw.U<W2>(1), Hw.U<W2>(0)) + Hw.Mux(pop, Hw.U<W2>(3),
            Hw.U<W2>(0))));
        Hw.Next(First, Hw.Mux(Hw.Read(Reset), Hw.Q(First), Hw.Mux(pop,
            Hw.Mux(Hw.Equal(Hw.Q(Count), Hw.U<W2>(2)), Hw.Q(Second),
            Hw.Mux(take, data, Hw.Q(First))), Hw.Mux(take &
            Hw.Equal(Hw.Q(Count), Hw.U<W2>(0)), data, Hw.Q(First)))));
        Hw.Next(Second, Hw.Mux(~Hw.Read(Reset) & take,
            Hw.Mux(~pop & Hw.Equal(Hw.Q(Count), Hw.U<W2>(1)) |
            pop & Hw.Equal(Hw.Q(Count), Hw.U<W2>(2)), data, Hw.Q(Second)),
            Hw.Q(Second)));
    }
}
