using CSharpHDL;
using BookWidths;

namespace Book.EX219;

[Module]
public sealed class TrialPRS {
    public Input<Logic4> Clock, Reset, Offer;
    public Input<Bits<W16>> Ar, Ai, Br, Bi, Wr, Wi;
    public Output<Logic4> Valid;
    public Output<Bits<W16>> Ur, Ui, Vr, Vi;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> PRr;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> PIi;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> PRi;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> PIr;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> PAr;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> PAi;
    [Initial("0")]
    public Register<Logic4> PValid;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> RReal;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> RImag;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> RAr;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> RAi;
    [Initial("0")]
    public Register<Logic4> RValid;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> SUr;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> SUi;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> SVr;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> SVi;
    [Initial("0")]
    public Register<Logic4> SValid;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> OutUr;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> OutUi;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> OutVr;
    [Initial("0000000000000000")]
    public Register<Bits<W16>> OutVi;
    [Initial("0")]
    public Register<Logic4> OutValid;

    [Combinational]
    public void Observe() {
        Hw.Drive(Valid, Hw.Q(OutValid));
        Hw.Drive(Ur, Hw.Q(OutUr));
        Hw.Drive(Ui, Hw.Q(OutUi));
        Hw.Drive(Vr, Hw.Q(OutVr));
        Hw.Drive(Vi, Hw.Q(OutVi));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var valid = Hw.Read(Offer);
        var ar = Hw.Read(Ar);
        var ai = Hw.Read(Ai);
        var br = Hw.AsSigned(Hw.Read(Br));
        var bi = Hw.AsSigned(Hw.Read(Bi));
        var wr = Hw.AsSigned(Hw.Read(Wr));
        var wi = Hw.AsSigned(Hw.Read(Wi));
        var rr = Hw.AsUnsigned(Hw.To<W32>.MultiplyFull(br, wr));
        var ii = Hw.AsUnsigned(Hw.To<W32>.MultiplyFull(bi, wi));
        var ri = Hw.AsUnsigned(Hw.To<W32>.MultiplyFull(br, wi));
        var ir = Hw.AsUnsigned(Hw.To<W32>.MultiplyFull(bi, wr));

        Hw.Next(PRr, Hw.Mux(reset, Hw.U<W32>(0), rr));
        rr = Hw.Q(PRr);
        Hw.Next(PIi, Hw.Mux(reset, Hw.U<W32>(0), ii));
        ii = Hw.Q(PIi);
        Hw.Next(PRi, Hw.Mux(reset, Hw.U<W32>(0), ri));
        ri = Hw.Q(PRi);
        Hw.Next(PIr, Hw.Mux(reset, Hw.U<W32>(0), ir));
        ir = Hw.Q(PIr);
        Hw.Next(PAr, Hw.Mux(reset, Hw.U<W16>(0), ar));
        ar = Hw.Q(PAr);
        Hw.Next(PAi, Hw.Mux(reset, Hw.U<W16>(0), ai));
        ai = Hw.Q(PAi);
        Hw.Next(PValid, Hw.Mux(reset, Logic4.Zero, valid));
        valid = Hw.Q(PValid);

        var real = Hw.Subtract(rr, ii);
        var imag = ri + ir;

        Hw.Next(RReal, Hw.Mux(reset, Hw.U<W32>(0), real));
        real = Hw.Q(RReal);
        Hw.Next(RImag, Hw.Mux(reset, Hw.U<W32>(0), imag));
        imag = Hw.Q(RImag);
        Hw.Next(RAr, Hw.Mux(reset, Hw.U<W16>(0), ar));
        ar = Hw.Q(RAr);
        Hw.Next(RAi, Hw.Mux(reset, Hw.U<W16>(0), ai));
        ai = Hw.Q(RAi);
        Hw.Next(RValid, Hw.Mux(reset, Logic4.Zero, valid));
        valid = Hw.Q(RValid);

        var aRe = Hw.To<W32>.SignExtend(Hw.AsSigned(ar));
        var aIm = Hw.To<W32>.SignExtend(Hw.AsSigned(ai));
        var x = Hw.ShiftLeft(Hw.AsUnsigned(aRe), 14);
        var y = Hw.ShiftLeft(Hw.AsUnsigned(aIm), 14);
        var ur = x + real;
        var ui = y + imag;
        var vr = Hw.Subtract(x, real);
        var vi = Hw.Subtract(y, imag);

        Hw.Next(SUr, Hw.Mux(reset, Hw.U<W32>(0), ur));
        ur = Hw.Q(SUr);
        Hw.Next(SUi, Hw.Mux(reset, Hw.U<W32>(0), ui));
        ui = Hw.Q(SUi);
        Hw.Next(SVr, Hw.Mux(reset, Hw.U<W32>(0), vr));
        vr = Hw.Q(SVr);
        Hw.Next(SVi, Hw.Mux(reset, Hw.U<W32>(0), vi));
        vi = Hw.Q(SVi);
        Hw.Next(SValid, Hw.Mux(reset, Logic4.Zero, valid));
        valid = Hw.Q(SValid);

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
        var resultUr = Hw.Mux(Hw.SignedLessThan(qUr, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qUr), high, vUr));

        var bUi = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(ui), zero),
            neg, pos);
        var qUi = Hw.ArithmeticShiftRight(Hw.AsSigned(ui + bUi), 15);
        var vUi = Hw.To<W16>.Truncate(Hw.AsUnsigned(qUi));
        var resultUi = Hw.Mux(Hw.SignedLessThan(qUi, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qUi), high, vUi));

        var bVr = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(vr), zero),
            neg, pos);
        var qVr = Hw.ArithmeticShiftRight(Hw.AsSigned(vr + bVr), 15);
        var vVr = Hw.To<W16>.Truncate(Hw.AsUnsigned(qVr));
        var resultVr = Hw.Mux(Hw.SignedLessThan(qVr, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qVr), high, vVr));

        var bVi = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned(vi), zero),
            neg, pos);
        var qVi = Hw.ArithmeticShiftRight(Hw.AsSigned(vi + bVi), 15);
        var vVi = Hw.To<W16>.Truncate(Hw.AsUnsigned(qVi));
        var resultVi = Hw.Mux(Hw.SignedLessThan(qVi, min), low,
            Hw.Mux(Hw.SignedLessThan(max, qVi), high, vVi));

        Hw.Next(OutUr, Hw.Mux(reset, Hw.U<W16>(0), resultUr));
        Hw.Next(OutUi, Hw.Mux(reset, Hw.U<W16>(0), resultUi));
        Hw.Next(OutVr, Hw.Mux(reset, Hw.U<W16>(0), resultVr));
        Hw.Next(OutVi, Hw.Mux(reset, Hw.U<W16>(0), resultVi));
        Hw.Next(OutValid, Hw.Mux(reset, Logic4.Zero, valid));
    }
}
