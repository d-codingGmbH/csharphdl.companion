using CSharpHDL;
using BookWidths;

namespace Book.EX037;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable, InValid, OutReady;
    public Input<Bits<W8>> InData;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W8>> OutData;
    [Initial("000")] public Register<Bits<W3>> Count;
    [Initial("0")] public Register<Logic4> Pending;
    [Initial("00000000")] public Register<Bits<W8>> Data;

    [Combinational]
    public void Observe() {
        Hw.Drive(InReady, ~Hw.Q(Pending) | Hw.Read(OutReady));
        Hw.Drive(OutValid, Hw.Q(Pending));
        Hw.Drive(OutData, Hw.Q(Data));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Count, Hw.Mux(Hw.Read(Reset), Hw.U<W3>(0), Hw.Mux(Hw.Read(Enable),
            Hw.Mux(Hw.Equal(Hw.Q(Count), Hw.U<W3>(5)), Hw.U<W3>(0),
            Hw.Q(Count) + Hw.U<W3>(1)), Hw.Q(Count))));
        Hw.Next(Pending, Hw.Mux(Hw.Read(InReady), Hw.Read(InValid), Hw.Q(Pending)));
        Hw.Next(Data, Hw.Mux(Hw.Read(InReady) & Hw.Read(InValid), Hw.Read(InData),
            Hw.Q(Data)));
    }
}
