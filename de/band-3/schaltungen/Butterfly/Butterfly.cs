using CSharpHDL;
using BookWidths;

namespace Book.EX218;

[Module]
public sealed class Butterfly {
    // Signed components. Unity at W is 16384. Keep |Wr|, |Wi| <= 16384
    // so the combined numerators and rounding bias fit in 32 bits.
    public Input<Bits<W16>> Ar, Ai, Br, Bi, Wr, Wi;
    public Output<Bits<W16>> Ur, Ui, Vr, Vi;

    [Combinational]
    public void Evaluate() {
        var br = Hw.AsSigned(Hw.Read(Br));
        var bi = Hw.AsSigned(Hw.Read(Bi));
        var wr = Hw.AsSigned(Hw.Read(Wr));
        var wi = Hw.AsSigned(Hw.Read(Wi));
        var rr = Hw.To<W32>.MultiplyFull(br, wr);
        var ii = Hw.To<W32>.MultiplyFull(bi, wi);
        var ri = Hw.To<W32>.MultiplyFull(br, wi);
        var ir = Hw.To<W32>.MultiplyFull(bi, wr);
        var real = Hw.Subtract(Hw.AsUnsigned(rr), Hw.AsUnsigned(ii));
        var imag = Hw.AsUnsigned(ri) + Hw.AsUnsigned(ir);

        var ar = Hw.To<W32>.SignExtend(Hw.AsSigned(Hw.Read(Ar)));
        var ai = Hw.To<W32>.SignExtend(Hw.AsSigned(Hw.Read(Ai)));
        var x = Hw.ShiftLeft(Hw.AsUnsigned(ar), 14);
        var y = Hw.ShiftLeft(Hw.AsUnsigned(ai), 14);
        var ur = x + real;
        var ui = y + imag;
        var vr = Hw.Subtract(x, real);
        var vi = Hw.Subtract(y, imag);

        // Round once after combination. Ties go away from zero.
        var zero = Hw.AsSigned(Hw.U<W32>(0));
        var neg = Hw.U<W32>(16383);
        var pos = Hw.U<W32>(16384);
        var min = Hw.AsSigned(Hw.U<W32>(0xffff8000));
        var max = Hw.AsSigned(Hw.U<W32>(32767));
        var low = Hw.U<W16>(32768);
        var high = Hw.U<W16>(32767);

        var bUr = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(ur), zero),
            neg, pos);
        var qUr = Hw.ArithmeticShiftRight(Hw.AsSigned(ur + bUr), 15);
        var vUr = Hw.To<W16>.Truncate(Hw.AsUnsigned(qUr));
        Hw.Drive(Ur, Hw.Mux(Hw.SignedLessThan(qUr, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qUr), high, vUr)));

        var bUi = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(ui), zero),
            neg, pos);
        var qUi = Hw.ArithmeticShiftRight(Hw.AsSigned(ui + bUi), 15);
        var vUi = Hw.To<W16>.Truncate(Hw.AsUnsigned(qUi));
        Hw.Drive(Ui, Hw.Mux(Hw.SignedLessThan(qUi, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qUi), high, vUi)));

        var bVr = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(vr), zero),
            neg, pos);
        var qVr = Hw.ArithmeticShiftRight(Hw.AsSigned(vr + bVr), 15);
        var vVr = Hw.To<W16>.Truncate(Hw.AsUnsigned(qVr));
        Hw.Drive(Vr, Hw.Mux(Hw.SignedLessThan(qVr, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qVr), high, vVr)));

        var bVi = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(vi), zero),
            neg, pos);
        var qVi = Hw.ArithmeticShiftRight(Hw.AsSigned(vi + bVi), 15);
        var vVi = Hw.To<W16>.Truncate(Hw.AsUnsigned(qVi));
        Hw.Drive(Vi, Hw.Mux(Hw.SignedLessThan(qVi, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qVi), high, vVi)));
    }
}
