using CSharpHDL;
using BookWidths;

namespace Book.EX033;

[Module]
public sealed class Hardware {
    public Input<Bits<W8>> A, B;
    public Output<Bits<W8>> Result;
    public Output<Logic4> Carry, Overflow;

    [Combinational]
    public void Evaluate() {
        var a = Hw.Read(A); var b = Hw.Read(B);
        var wide = Hw.To<W9>.ZeroExtend(a) + Hw.To<W9>.ZeroExtend(b);
        var r = Hw.To<W8>.Truncate(wide);
        var sa = Hw.To<W1>.Slice(a, 7, 7);
        var sb = Hw.To<W1>.Slice(b, 7, 7);
        var sr = Hw.To<W1>.Slice(r, 7, 7);
        Hw.Drive(Result, r);
        Hw.Drive(Carry, Hw.Equal(Hw.To<W1>.Slice(wide, 8, 8), Hw.U<W1>(1)));
        Hw.Drive(Overflow, Hw.Equal(sa, sb) & ~Hw.Equal(sa, sr));
    }
}
