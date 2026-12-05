using CSharpHDL;
using BookWidths;

namespace Book.EX006;

[Module]
public sealed class Hardware {
    public Input<Bits<W2>> Select;
    public Input<Bits<W4>> D0, D1, D2, D3, A, B;
    public Output<Bits<W4>> Y, OneHot;
    public Output<Bits<W5>> Sum;

    [Combinational]
    public void Evaluate() {
        var s = Hw.Read(Select);
        Hw.Drive(Y, Hw.Mux(Hw.Equal(s, Hw.U<W2>(0)), Hw.Read(D0),
            Hw.Mux(Hw.Equal(s, Hw.U<W2>(1)), Hw.Read(D1), Hw.Mux(Hw.Equal(s, Hw.U<W2>(2)),
            Hw.Read(D2), Hw.Read(D3)))));
        Hw.Drive(OneHot, Hw.ShiftLeft(Hw.U<W4>(1), s));
        Hw.Drive(Sum, Hw.To<W5>.ZeroExtend(Hw.Read(A)) +
            Hw.To<W5>.ZeroExtend(Hw.Read(B)));
    }
}
