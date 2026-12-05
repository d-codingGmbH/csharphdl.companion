using CSharpHDL;
using BookWidths;

namespace Book.EX121;

[Module]
public sealed class Hardware {
    // BEQ, BNE, BLT, BGE, BLTU, BGEU, JAL, JALR = 0..7.
    public Input<Bits<W3>> Operation;
    public Input<Bits<W32>> PC, A, B, Immediate;
    public Input<Bits<W5>> Destination;
    public Output<Bits<W32>> NextPC, Target, Link;
    public Output<Logic4> Taken, Misaligned, WriteLink;

    [Combinational]
    public void Evaluate() {
        var pc = Hw.Read(PC);
        var a = Hw.Read(A);
        var b = Hw.Read(B);
        var op = Hw.Read(Operation);
        var fallthrough = pc + Hw.U<W32>(4);
        var less = Hw.UnsignedLessThan(a, b);
        var signedLess = Hw.SignedLessThan(Hw.AsSigned(a), Hw.AsSigned(b));
        var equal = Hw.Equal(a, b);
        var taken = equal;
        taken = Hw.Mux(Hw.Equal(op, Hw.U<W3>(1)), ~equal, taken);
        taken = Hw.Mux(Hw.Equal(op, Hw.U<W3>(2)), signedLess, taken);
        taken = Hw.Mux(Hw.Equal(op, Hw.U<W3>(3)), ~signedLess, taken);
        taken = Hw.Mux(Hw.Equal(op, Hw.U<W3>(4)), less, taken);
        taken = Hw.Mux(Hw.Equal(op, Hw.U<W3>(5)), ~less, taken);
        var jump = Hw.Equal(op, Hw.U<W3>(6)) | Hw.Equal(op, Hw.U<W3>(7));
        taken = taken | jump;
        var jalr = Hw.Equal(op, Hw.U<W3>(7));
        var target = Hw.Mux(jalr, a, pc) + Hw.Read(Immediate);
        target = Hw.Mux(jalr, target & Hw.U<W32>(0xfffffffe), target);
        var misaligned = taken & ~Hw.Equal(Hw.To<W2>.Truncate(target),
            Hw.U<W2>(0));
        Hw.Drive(Taken, taken);
        Hw.Drive(Misaligned, misaligned);
        Hw.Drive(Target, target);
        Hw.Drive(NextPC, Hw.Mux(misaligned, pc, Hw.Mux(taken, target, fallthrough)));
        Hw.Drive(Link, fallthrough);
        Hw.Drive(WriteLink, ~misaligned & (jump &
            ~Hw.Equal(Hw.Read(Destination), Hw.U<W5>(0))));
    }
}
