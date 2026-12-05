using CSharpHDL;
using BookWidths;

namespace Book.EX048;

[Module]
public sealed class Hardware {
    public Input<Bits<W8>> A, B, Threshold;
    public Output<Bits<W8>> Y;
    public Output<Logic4> Overflow, Alarm;

    [Combinational]
    public void Evaluate() {
        var wide = Hw.To<W9>.ZeroExtend(Hw.Read(A)) +
            Hw.To<W9>.ZeroExtend(Hw.Read(B));
        var carry = Hw.Equal(Hw.To<W1>.Slice(wide, 8, 8), Hw.U<W1>(1));
        Hw.Drive(Overflow, carry);
        Hw.Drive(Y, Hw.Mux(carry, Hw.U<W8>(255), Hw.To<W8>.Truncate(wide)));
        Hw.Drive(Alarm, Hw.UnsignedLessThan(Hw.Read(Threshold), Hw.Read(A)));
    }
}
