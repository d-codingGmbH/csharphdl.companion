using CSharpHDL;
using BookWidths;

namespace Book.EX193;

[Module]
public sealed class Magnitude {
    public Input<Bits<W12>> Sample;
    public Output<Bits<W12>> Value;

    [Combinational]
    public void Evaluate() {
        var x = Hw.Read(Sample);
        var zero = Hw.U<W12>(0);
        var negative = Hw.SignedLessThan(Hw.AsSigned(x),
            Hw.AsSigned(zero));
        Hw.Drive(Value, Hw.Mux(negative, Hw.Subtract(zero, x), x));
    }
}
