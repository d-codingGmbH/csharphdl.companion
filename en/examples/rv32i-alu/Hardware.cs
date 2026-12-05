using CSharpHDL;
using BookWidths;

namespace Book.EX116;

[Module]
public sealed class Hardware {
    // ADD, SUB, AND, OR, XOR, SLT, SLTU, SLL, SRL, SRA = 0..9.
    public Input<Bits<W4>> Operation;
    public Input<Bits<W32>> A, B;
    public Output<Bits<W32>> Result;

    [Combinational]
    public void Evaluate() {
        var a = Hw.Read(A);
        var b = Hw.Read(B);
        var subtract = a - b;
        var less = Hw.UnsignedLessThan(a, b);
        var signedLess = Hw.SignedLessThan(Hw.AsSigned(a), Hw.AsSigned(b));
        var count = Hw.To<W5>.Slice(b, 4, 0);
        var result = a + b;
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(1)), subtract, result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(2)), a & b, result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(3)), a | b, result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(4)), a ^ b, result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(5)),
            Hw.Mux(signedLess, Hw.U<W32>(1), Hw.U<W32>(0)), result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(6)),
            Hw.Mux(less, Hw.U<W32>(1), Hw.U<W32>(0)), result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(7)),
            Hw.ShiftLeft(a, count), result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(8)),
            Hw.LogicalShiftRight(a, count), result);
        result = Hw.Mux(Hw.Equal(Hw.Read(Operation), Hw.U<W4>(9)),
            Hw.AsUnsigned(Hw.ArithmeticShiftRight(Hw.AsSigned(a), count)), result);
        Hw.Drive(Result, result);
    }
}
