using CSharpHDL;
using BookWidths;

namespace Book.EX189;

[Module]
public sealed class HalfCut {
    public Input<Logic4> Clock, Reset, Offer;
    public Input<Bits<W32>> Data;
    public Output<Logic4> Valid;
    public Output<Bits<W32>> Value;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> R0;
    [Initial("0")]
    public Register<Logic4> V0;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> R1;
    [Initial("0")]
    public Register<Logic4> V1;

    [Combinational]
    public void Observe() {
        Hw.Drive(Value, Hw.Q(R1));
        Hw.Drive(Valid, Hw.Q(V1));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var s0 = Hw.Read(Data) + Hw.U<W32>(0x12345679);
        var x0 = Hw.To<W32>.Concat(Hw.To<W31>.Slice(s0, 30, 0),
            Hw.To<W1>.Slice(s0, 31, 31));
        var s1 = x0 + Hw.U<W32>(0x37591b2d);
        var x1 = Hw.To<W32>.Concat(Hw.To<W31>.Slice(s1, 30, 0),
            Hw.To<W1>.Slice(s1, 31, 31));
        Hw.Next(R0, Hw.Mux(reset, Hw.U<W32>(0), x1));
        Hw.Next(V0, Hw.Mux(reset, Logic4.Zero, Hw.Read(Offer)));
        var s2 = Hw.Q(R0) + Hw.U<W32>(0x6c4a280f);
        var x2 = Hw.To<W32>.Concat(Hw.To<W31>.Slice(s2, 30, 0),
            Hw.To<W1>.Slice(s2, 31, 31));
        var s3 = x2 + Hw.U<W32>(0x27b31589);
        var x3 = Hw.To<W32>.Concat(Hw.To<W31>.Slice(s3, 30, 0),
            Hw.To<W1>.Slice(s3, 31, 31));
        Hw.Next(R1, Hw.Mux(reset, Hw.U<W32>(0), x3));
        Hw.Next(V1, Hw.Mux(reset, Logic4.Zero, Hw.Q(V0)));
    }
}
