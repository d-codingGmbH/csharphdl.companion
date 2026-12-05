using CSharpHDL;
using BookWidths;

namespace Book.EX008;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Request, Finish, Ack;
    [Initial("00")] public Register<Bits<W2>> State;
    public Output<Logic4> Ready, Valid;

    [Combinational]
    public void Observe() {
        Hw.Drive(Ready, Hw.Equal(Hw.Q(State), Hw.U<W2>(0)));
        Hw.Drive(Valid, Hw.Equal(Hw.Q(State), Hw.U<W2>(2)));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var q = Hw.Q(State);
        var next = Hw.Mux(Hw.Equal(q, Hw.U<W2>(0)), Hw.Mux(Hw.Read(Request), Hw.U<W2>(1),
            q), Hw.Mux(Hw.Equal(q, Hw.U<W2>(1)), Hw.Mux(Hw.Read(Finish), Hw.U<W2>(2), q),
            Hw.Mux(Hw.Equal(q, Hw.U<W2>(2)), Hw.Mux(Hw.Read(Ack), Hw.U<W2>(0), q),
            Hw.U<W2>(0))));
        Hw.Next(State, Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), next));
    }
}
