using CSharpHDL;
using BookWidths;

namespace Book.Schedules;

[Module]
public sealed class Scheduled {
    public Input<Logic4> Clock, Request, Valid, SelectSlow;
    public Input<Bits<W5>> X, Y;
    public Output<Logic4> Ready, OutputValid;
    public Output<Bits<W5>> Result;
    public Signal<Logic4> Reset, Accept;
    [Initial("1")] public Register<Logic4> Release0, Release1;
    [Initial("0")] public Register<Logic4> Phase, V0, V1, V2, S0, S1;
    [Initial("00000")] public Register<Bits<W5>> Sum, AlignedSum, Mix, Doubled, Word;

    [Combinational]
    public void Observe() {
        var reset = Hw.Read(Request) | Hw.Q(Release1);
        var ready = ~reset & ~Hw.Q(Phase);
        Hw.Drive(Reset, reset);
        Hw.Drive(Ready, ready);
        Hw.Drive(Accept, ready & Hw.Read(Valid));
        Hw.Drive(OutputValid, Hw.Q(V2));
        Hw.Drive(Result, Hw.Q(Word));
    }

    [Clocked(nameof(Clock))]
    public void Step() {
        Hw.Next(Release0, Hw.Read(Request));
        Hw.Next(Release1, Hw.Read(Request) | Hw.Q(Release0));
        Hw.Next(Phase, ~Hw.Read(Reset) & ~Hw.Q(Phase));
        Hw.Next(V0, Hw.Read(Accept));
        Hw.Next(V1, ~Hw.Read(Reset) & Hw.Q(V0));
        var publish = ~Hw.Read(Reset) & Hw.Q(V1);
        Hw.Next(V2, publish);

        Hw.Next(S0, Hw.Read(SelectSlow));
        Hw.Next(S1, Hw.Q(S0));
        Hw.Next(Sum, Hw.Read(X) + Hw.Read(Y));
        Hw.Next(Mix, Hw.Read(X) ^ Hw.Read(Y));
        Hw.Next(AlignedSum, Hw.Q(Sum));
        Hw.Next(Doubled, Hw.ShiftLeft(Hw.Q(Mix), 1));
        var selected = Hw.Mux(Hw.Q(S1), Hw.Q(Doubled), Hw.Q(AlignedSum));
        Hw.Next(Word, Hw.Mux(publish, selected, Hw.U<W5>(0)));
    }
}
