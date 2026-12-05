using CSharpHDL;
using BookWidths;

namespace Book.EX087;

[Module]
public sealed class Hardware {
    public Input<Bits<W8>> B;
    public Output<SignedBits<W16>> SignExtended;
    public Output<Bits<W16>> ZeroExtended, ExtendAfterAdd, AddAfterExtend;
    public Output<Logic4> SignedLessThanOne, UnsignedLessThanOne;

    [Combinational]
    public void Evaluate() {
        var b = Hw.Read(B);
        Hw.Drive(SignExtended, Hw.To<W16>.SignExtend(Hw.AsSigned(b)));
        Hw.Drive(ZeroExtended, Hw.To<W16>.ZeroExtend(b));
        Hw.Drive(ExtendAfterAdd, Hw.To<W16>.ZeroExtend(b + Hw.U<W8>(1)));
        Hw.Drive(AddAfterExtend, Hw.To<W16>.ZeroExtend(b) + Hw.U<W16>(1));
        var negative = Hw.Equal(Hw.To<W1>.Slice(b, 7, 7), Hw.U<W1>(1));
        var zero = Hw.Equal(b, Hw.U<W8>(0));
        Hw.Drive(SignedLessThanOne, negative | zero);
        Hw.Drive(UnsignedLessThanOne, zero);
    }
}
