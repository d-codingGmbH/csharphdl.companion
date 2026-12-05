using CSharpHDL;

namespace Book.Foreign;

// The foreign combinational result arrives through an explicit boundary port.
// The book binding connects ForeignX -> original HDL -> ForeignY.
[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> InData, ForeignY;
    public Output<Bits<W8>> ForeignX, OutData;
    public Output<Logic4> InReady, OutValid;
    [Initial("0")] public Register<Logic4> Pending;
    [Initial("00000000")] public Register<Bits<W8>> Data;

    [Combinational]
    public void Observe() {
        Hw.Drive(ForeignX, Hw.Read(InData));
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
        Hw.Next(Data, Hw.Mux(~Hw.Read(Reset) & takeIn, Hw.Read(ForeignY),
            Hw.Q(Data)));
    }
}
