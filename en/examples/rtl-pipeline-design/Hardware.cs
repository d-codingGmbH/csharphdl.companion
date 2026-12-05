using CSharpHDL;
using BookWidths;

namespace Book.EX047;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, InValid, OutReady;
    public Input<Bits<W8>> A, B, C;
    public Output<Logic4> InReady, OutValid;
    public Output<Bits<W17>> OutData;
    [Initial("0")] public Register<Logic4> V0;
    [Initial("0")] public Register<Logic4> V1;
    [Initial("0000000000000000")] public Register<Bits<W16>> Product;
    [Initial("00000000")] public Register<Bits<W8>> Addend;
    [Initial("00000000000000000")] public Register<Bits<W17>> Result;

    [Combinational]
    public void Observe() {
        Hw.Drive(InReady, ~Hw.Q(V1) | Hw.Read(OutReady));
        Hw.Drive(OutValid, Hw.Q(V1)); Hw.Drive(OutData, Hw.Q(Result));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var advance = ~Hw.Read(Reset) & Hw.Read(InReady);
        var accept = advance & Hw.Read(InValid);
        Hw.Next(V0, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(advance, Hw.Read(InValid),
            Hw.Q(V0))));
        Hw.Next(V1, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(advance, Hw.Q(V0),
            Hw.Q(V1))));
        Hw.Next(Product, Hw.Mux(accept, Hw.To<W16>.MultiplyFull(Hw.Read(A), Hw.Read(B)),
            Hw.Q(Product)));
        Hw.Next(Addend, Hw.Mux(accept, Hw.Read(C), Hw.Q(Addend)));
        Hw.Next(Result,
            Hw.Mux(advance & Hw.Q(V0), Hw.To<W17>.ZeroExtend(Hw.Q(Product)) +
            Hw.To<W17>.ZeroExtend(Hw.Q(Addend)), Hw.Q(Result)));
    }
}
