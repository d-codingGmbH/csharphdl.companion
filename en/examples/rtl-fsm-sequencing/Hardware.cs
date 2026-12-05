using CSharpHDL;
using BookWidths;

namespace Book.EX049;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Start, Done, Ready;
    [Initial("00")] public Register<Bits<W2>> State;
    public Output<Logic4> CanStart, Work, Valid, Accept, Transfer;

    [Combinational]
    public void Observe() {
        Hw.Drive(CanStart, Hw.Equal(Hw.Q(State), Hw.U<W2>(0)));
        Hw.Drive(Work, Hw.Equal(Hw.Q(State), Hw.U<W2>(1)));
        Hw.Drive(Accept, ~Hw.Read(Reset) & (Hw.Read(CanStart) &
            Hw.Read(Start)));
        Hw.Drive(Transfer, ~Hw.Read(Reset) & (Hw.Read(Valid) &
            Hw.Read(Ready)));
        Hw.Drive(Valid, Hw.Equal(Hw.Q(State), Hw.U<W2>(2)));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var q = Hw.Q(State);
        var next = Hw.Mux(Hw.Equal(q, Hw.U<W2>(0)), Hw.Mux(Hw.Read(Start), Hw.U<W2>(1),
            q), Hw.Mux(Hw.Equal(q, Hw.U<W2>(1)), Hw.Mux(Hw.Read(Done), Hw.U<W2>(2), q),
            Hw.Mux(Hw.Equal(q, Hw.U<W2>(2)), Hw.Mux(Hw.Read(Ready), Hw.U<W2>(0), q),
            Hw.U<W2>(0))));
        Hw.Next(State, Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), next));
    }
}
