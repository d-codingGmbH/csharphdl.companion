using CSharpHDL;
using BookWidths;

namespace Book.EX104;

[Module]
public class Buffer {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> InData;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W8>> OutData;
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
        var takeIn = Hw.Read(InValid) & Hw.Read(InReady);
        var takeOut = Hw.Read(OutValid) & Hw.Read(OutReady);
        Hw.Next(Pending, Hw.Mux(Hw.Read(Reset), Logic4.Zero,
            Hw.Mux(takeIn, Logic4.One, Hw.Mux(takeOut, Logic4.Zero, Hw.Q(Pending)))));
        Hw.Next(Data, Hw.Mux(~Hw.Read(Reset) & takeIn,
            Hw.Read(InData) ^ Hw.U<W8>(255), Hw.Q(Data)));
    }
}

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> InData;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W8>> OutData;
    [Instance]
    [Connect("Clock", nameof(Clock))]
    [Connect("Reset", nameof(Reset))]
    [Connect("InValid", nameof(InValid))]
    [Connect("InData", nameof(InData))]
    [Connect("InReady", nameof(InReady))]
    [Connect("OutValid", "Second.InValid")]
    [Connect("OutData", "Second.InData")]
    [Connect("OutReady", "Second.InReady")]
    public Buffer First;
    [Instance]
    [Connect("Clock", nameof(Clock))]
    [Connect("Reset", nameof(Reset))]
    [Connect("OutValid", nameof(OutValid))]
    [Connect("OutData", nameof(OutData))]
    [Connect("OutReady", nameof(OutReady))]
    public Buffer Second;
}
