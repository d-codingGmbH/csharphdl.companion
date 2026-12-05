using BookWidths;
using CSharpHDL;

namespace Book.PortableFifo;

[Module]
public sealed class Fifo {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> InData;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W8>> OutData;

    [Initial("0")] public Register<Logic4> Occupied, Full;
    [Initial("00000000")] public Register<Bits<W8>> Head, Tail;

    [Combinational]
    public void Observe() {
        var enabled = ~Hw.Read(Reset);
        Hw.Drive(InReady, enabled & (~Hw.Q(Full) | Hw.Read(OutReady)));
        Hw.Drive(OutValid, enabled & Hw.Q(Occupied));
        Hw.Drive(OutData, Hw.Q(Head));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var push = Hw.Read(InValid) & Hw.Read(InReady);
        var pop = Hw.Read(OutReady) & Hw.Read(OutValid);
        var secondStays = Hw.Q(Full) & ~pop;
        var firstStays = Hw.Q(Occupied) & ~pop;
        var retained = firstStays | Hw.Q(Full);
        var word = Hw.Read(InData);

        Hw.Next(Occupied, ~Hw.Read(Reset) & (retained | push));
        Hw.Next(Full, ~Hw.Read(Reset) & (secondStays |
            push & retained));
        Hw.Next(Head, Hw.Mux(Hw.Q(Full) & pop, Hw.Q(Tail),
            Hw.Mux(push & ~retained, word, Hw.Q(Head))));
        Hw.Next(Tail, Hw.Mux(push & retained, word, Hw.Q(Tail)));
    }
}
