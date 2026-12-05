using CSharpHDL;
using BookWidths;

namespace Book.EX052;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Start, Done, Ack;
    [Initial("001")] public Register<Bits<W3>> State;
    public Output<Logic4> Ready, Busy, Valid;

    [Combinational]
    public void Observe() {
        Hw.Drive(Ready, Hw.Equal(Hw.Q(State), Hw.U<W3>(1)));
        Hw.Drive(Busy, Hw.Equal(Hw.Q(State), Hw.U<W3>(2)));
        Hw.Drive(Valid, Hw.Equal(Hw.Q(State), Hw.U<W3>(4)));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var q = Hw.Q(State);
        var next = Hw.Mux(Hw.Equal(q, Hw.U<W3>(1)), Hw.Mux(Hw.Read(Start), Hw.U<W3>(2),
            q), Hw.Mux(Hw.Equal(q, Hw.U<W3>(2)), Hw.Mux(Hw.Read(Done), Hw.U<W3>(4), q),
            Hw.Mux(Hw.Equal(q, Hw.U<W3>(4)), Hw.Mux(Hw.Read(Ack), Hw.U<W3>(1), q),
            Hw.U<W3>(1))));
        Hw.Next(State, Hw.Mux(Hw.Read(Reset), Hw.U<W3>(1), next));
    }
}
