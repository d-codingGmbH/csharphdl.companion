using CSharpHDL;
using BookWidths;

namespace Book.EX119;

[Module]
public sealed class Hardware {
    public Input<Bits<W32>> Instruction;
    public Output<SignedBits<W32>> I, S, B, J;
    public Output<Bits<W32>> U;

    [Combinational]
    public void Decode() {
        var word = Hw.Read(Instruction);
        var i = Hw.To<W12>.Slice(word, 31, 20);
        var s = Hw.To<W12>.Concat(Hw.To<W7>.Slice(word, 31, 25),
            Hw.To<W5>.Slice(word, 11, 7));
        var b = Hw.To<W13>.Concat(Hw.To<W2>.Concat(Hw.To<W1>.Slice(word, 31, 31),
            Hw.To<W1>.Slice(word, 7, 7)), Hw.To<W11>.Concat(Hw.To<W6>.Slice(word, 30, 25),
            Hw.To<W5>.Concat(Hw.To<W4>.Slice(word, 11, 8), Hw.U<W1>(0))));
        var j = Hw.To<W21>.Concat(Hw.To<W9>.Concat(Hw.To<W1>.Slice(word, 31, 31),
            Hw.To<W8>.Slice(word, 19, 12)), Hw.To<W12>.Concat(Hw.To<W1>.Slice(word, 20,
            20), Hw.To<W11>.Concat(Hw.To<W10>.Slice(word, 30, 21), Hw.U<W1>(0))));
        Hw.Drive(I, Hw.To<W32>.SignExtend(Hw.AsSigned(i)));
        Hw.Drive(S, Hw.To<W32>.SignExtend(Hw.AsSigned(s)));
        Hw.Drive(B, Hw.To<W32>.SignExtend(Hw.AsSigned(b)));
        Hw.Drive(J, Hw.To<W32>.SignExtend(Hw.AsSigned(j)));
        Hw.Drive(U, word & Hw.U<W32>(0xfffff000));
    }
}
