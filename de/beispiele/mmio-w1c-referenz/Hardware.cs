using CSharpHDL;
using BookWidths;

namespace Book.EX127;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, TargetReady, Valid, Write, Lane0, WriteBit, Event;
    public Input<Logic4> ResponseError, Unsupported;
    public Output<Logic4> Ready, Accepted, Failed, ReadBit;
    [Initial("0")] public Register<Logic4> Sticky;
    [Initial("0")] public Register<Logic4> Armed;

    [Combinational]
    public void Observe() {
        Hw.Drive(Ready, ~Hw.Read(Reset) & (Hw.Read(TargetReady) &
            Hw.Q(Armed)));
        Hw.Drive(Accepted, Hw.Read(Valid) & Hw.Read(Ready));
        Hw.Drive(Failed, Hw.Read(Accepted) & (Hw.Read(ResponseError) |
            Hw.Read(Unsupported)));
        Hw.Drive(ReadBit, Hw.Q(Sticky) & (Hw.Read(Accepted) &
            (~Hw.Read(Failed) & (~Hw.Read(Write) &
            Hw.Read(Lane0)))));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var clear = Hw.Read(Accepted) & (~Hw.Read(Failed) &
            (Hw.Read(Write) & (Hw.Read(Lane0) & Hw.Read(WriteBit))));
        Hw.Next(Sticky, Hw.Mux(Hw.Read(Reset), Logic4.Zero,
            Hw.Read(Event) | Hw.Q(Sticky) & ~clear));
        Hw.Next(Armed, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Accepted),
            Logic4.Zero, Hw.Mux(~Hw.Read(Valid), Logic4.One, Hw.Q(Armed)))));
    }
}
