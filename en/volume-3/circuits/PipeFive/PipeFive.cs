using CSharpHDL;
using BookWidths;

namespace Book.EX199;

// In-order F/R/X/M/W. Fetch is a combinational ROM indexed by FetchPC.
// The lab implements LUI, ADD, SUB, ADDI, LW, SW, BEQ and BNE with word alignment.
[Module]
public sealed class PipeFive {
    public Input<Logic4> Clock, Reset, Present, Ready, Error;
    public Input<Bits<W32>> Instruction, LoadData;
    public Output<Bits<W32>> FetchPC, Address, StoreData, RetirePC, Result, FaultPC;
    public Output<Bits<W5>> Destination;
    public Output<Logic4> Request, Write, Retire, Fault;

    [HardwareArray(32)]
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>>[] Words;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> PC, RAddr, RWord, XAddr, XA, XB, XDelta;
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>> MAddr, MSum, MData, WAddr, WData, StopPC;
    [Initial("00000")]
    public Register<Bits<W5>> XDest, MDest, WDest;
    [Initial("0")]
    public Register<Logic4> R, X, M, W, Stop;
    [Initial("0")]
    public Register<Logic4> XAdd, XSub, XLoad, XStore, XBranch, XNe, XBad;
    [Initial("0")]
    public Register<Logic4> MLoad, MStore, MBad;

    [Combinational]
    public void Observe() {
        var zero = Hw.U<W32>(0);
        var request = ~Hw.Read(Reset) & Hw.Q(M) & ~Hw.Q(MBad)
            & (Hw.Q(MLoad) | Hw.Q(MStore));
        var retire = Hw.Q(W) & ~Hw.Read(Reset);
        var dest = Hw.Mux(retire, Hw.Q(WDest), Hw.U<W5>(0));
        Hw.Drive(FetchPC, Hw.Q(PC));
        Hw.Drive(Request, request);
        Hw.Drive(Write, request & Hw.Q(MStore));
        Hw.Drive(Address, Hw.Mux(request, Hw.Q(MSum), zero));
        Hw.Drive(StoreData, Hw.Mux(request & Hw.Q(MStore), Hw.Q(MData), zero));
        Hw.Drive(Retire, retire);
        Hw.Drive(RetirePC, Hw.Mux(retire, Hw.Q(WAddr), zero));
        Hw.Drive(Destination, dest);
        Hw.Drive(Result, Hw.Mux(Hw.Equal(dest, Hw.U<W5>(0)), zero, Hw.Q(WData)));
        Hw.Drive(Fault, Hw.Q(Stop));
        Hw.Drive(FaultPC, Hw.Q(StopPC));
    }

    [Clocked(nameof(Clock))]
    public void Advance() {
        var z = Hw.U<W32>(0);
        var none = Hw.U<W5>(0);
        var reset = Hw.Read(Reset);
        var wait = Hw.Read(Request) & ~Hw.Read(Ready);
        var fail = Hw.Q(M) & (Hw.Q(MBad) |
            (Hw.Read(Request) & Hw.Read(Ready) & Hw.Read(Error)));
        var stop = reset | Hw.Q(Stop) | fail;
        var fromM = Hw.Mux(Hw.Q(MLoad), Hw.Read(LoadData), Hw.Q(MSum));
        Hw.Next(Stop, ~reset & (Hw.Q(Stop) | fail));
        Hw.Next(StopPC, Hw.Mux(reset, z, Hw.Mux(fail, Hw.Q(MAddr), Hw.Q(StopPC))));

        // W drains once even while M is waiting or reports a precise error.
        var wd = Hw.Q(WDest);
        var wb = Hw.Q(W) & ~Hw.Equal(wd, none);
        Hw.Next(W, ~stop & ~wait & Hw.Q(M));
        Hw.Next(WAddr, Hw.Q(MAddr));
        Hw.Next(WDest, Hw.Q(MDest));
        Hw.Next(WData, fromM);

        var xa = Hw.Q(XA);
        var xb = Hw.Q(XB);
        var rhs = Hw.Mux(Hw.Q(XAdd), xb, Hw.Q(XDelta));
        var sum = Hw.Mux(Hw.Q(XSub), Hw.Subtract(xa, xb), xa + rhs);
        var target = Hw.Q(XAddr) + Hw.Q(XDelta);
        var taken = Hw.Q(X) & Hw.Q(XBranch) & (Hw.Equal(xa, xb) ^ Hw.Q(XNe));
        var badData = (Hw.Q(XLoad) | Hw.Q(XStore))
            & ~Hw.Equal(sum & Hw.U<W32>(3), z);
        var badTarget = taken & ~Hw.Equal(target & Hw.U<W32>(3), z);
        var bad = Hw.Q(XBad) | badData | badTarget;
        Hw.Next(M, ~stop & Hw.Mux(wait, Hw.Q(M), Hw.Q(X)));
        Hw.Next(MAddr, Hw.Mux(wait, Hw.Q(MAddr), Hw.Q(XAddr)));
        Hw.Next(MSum, Hw.Mux(wait, Hw.Q(MSum), sum));
        Hw.Next(MData, Hw.Mux(wait, Hw.Q(MData), xb));
        Hw.Next(MDest, Hw.Mux(wait, Hw.Q(MDest), Hw.Q(XDest)));
        Hw.Next(MLoad, Hw.Mux(wait, Hw.Q(MLoad), Hw.Q(XLoad)));
        Hw.Next(MStore, Hw.Mux(wait, Hw.Q(MStore), Hw.Q(XStore)));
        Hw.Next(MBad, Hw.Mux(wait, Hw.Q(MBad), bad));

        var word = Hw.Q(RWord);
        var opcode = Hw.To<W7>.Slice(word, 6, 0);
        var f3 = Hw.To<W3>.Slice(word, 14, 12);
        var f7 = Hw.To<W7>.Slice(word, 31, 25);
        var ra = Hw.To<W5>.Slice(word, 19, 15);
        var rb = Hw.To<W5>.Slice(word, 24, 20);
        var rd = Hw.To<W5>.Slice(word, 11, 7);
        var plain = Hw.Equal(f3, Hw.U<W3>(0));
        var rr = Hw.Equal(opcode, Hw.U<W7>(51)) & plain;
        var add = rr & Hw.Equal(f7, Hw.U<W7>(0));
        var sub = rr & Hw.Equal(f7, Hw.U<W7>(32));
        var addi = Hw.Equal(opcode, Hw.U<W7>(19)) & plain;
        var lw = Hw.Equal(opcode, Hw.U<W7>(3)) & Hw.Equal(f3, Hw.U<W3>(2));
        var sw = Hw.Equal(opcode, Hw.U<W7>(35)) & Hw.Equal(f3, Hw.U<W3>(2));
        var ne = Hw.Equal(f3, Hw.U<W3>(1));
        var br = Hw.Equal(opcode, Hw.U<W7>(99)) & (plain | ne);
        var upper = Hw.Equal(opcode, Hw.U<W7>(55));
        var writes = add | sub | addi | lw | upper;
        var useB = add | sub | sw | br;
        var legal = writes | sw | br;
        var si = Hw.To<W12>.Concat(f7, rd);
        var ii = Hw.To<W12>.Slice(word, 31, 20);
        var bi = Hw.To<W13>.Concat(Hw.To<W2>.Concat(Hw.To<W1>.Slice(word, 31, 31),
            Hw.To<W1>.Slice(word, 7, 7)), Hw.To<W11>.Concat(Hw.To<W6>.Slice(word, 30, 25),
            Hw.To<W5>.Concat(Hw.To<W4>.Slice(word, 11, 8), Hw.U<W1>(0))));
        var step = Hw.Mux(br, Hw.AsUnsigned(Hw.To<W32>.SignExtend(Hw.AsSigned(bi))),
            Hw.AsUnsigned(Hw.To<W32>.SignExtend(Hw.AsSigned(Hw.Mux(sw, si, ii)))));

        step = Hw.Mux(upper, word & Hw.U<W32>(0xfffff000), step);

        // A later matching writer overrides every older one, even for a load.
        var a = z;
        var b = z;
        for (int i = 0; i < 32; i += 1) {
            Hw.Next(Words[i], Hw.Mux(reset, z,
                Hw.Mux(Hw.And(wb, Hw.Equal(wd, Hw.U<W5>((ulong)i))),
                Hw.Q(WData), Hw.Q(Words[i]))));
            a = Hw.Mux(Hw.Equal(ra, Hw.U<W5>((ulong)i)), Hw.Q(Words[i]), a);
            b = Hw.Mux(Hw.Equal(rb, Hw.U<W5>((ulong)i)), Hw.Q(Words[i]), b);
        }
        a = Hw.Mux(wb & Hw.Equal(ra, wd), Hw.Q(WData), a);
        b = Hw.Mux(wb & Hw.Equal(rb, wd), Hw.Q(WData), b);
        var md = Hw.Q(MDest);
        var mw = Hw.Q(M) & ~Hw.Equal(md, none);
        a = Hw.Mux(mw & Hw.Equal(ra, md), fromM, a);
        b = Hw.Mux(mw & Hw.Equal(rb, md), fromM, b);
        var xd = Hw.Q(XDest);
        var xw = Hw.Q(X) & ~Hw.Equal(xd, none);
        var matchA = xw & Hw.Equal(ra, xd);
        var matchB = xw & Hw.Equal(rb, xd);
        a = Hw.Mux(matchA, sum, a);
        b = Hw.Mux(matchB, sum, b);
        var hazard = Hw.Q(R) & legal & ~upper & Hw.Q(XLoad)
            & (matchA | (useB & matchB));

        Hw.Next(X, ~stop & Hw.Mux(wait, Hw.Q(X), Hw.Q(R) & ~hazard & ~taken));
        Hw.Next(XAddr, Hw.Mux(wait, Hw.Q(XAddr), Hw.Q(RAddr)));
        Hw.Next(XA, Hw.Mux(wait, xa, Hw.Mux(upper, z, a)));
        Hw.Next(XB, Hw.Mux(wait, xb, b));
        Hw.Next(XDelta, Hw.Mux(wait, Hw.Q(XDelta), step));
        Hw.Next(XDest, Hw.Mux(wait, xd, Hw.Mux(writes, rd, none)));
        Hw.Next(XAdd, Hw.Mux(wait, Hw.Q(XAdd), add));
        Hw.Next(XSub, Hw.Mux(wait, Hw.Q(XSub), sub));
        Hw.Next(XLoad, Hw.Mux(wait, Hw.Q(XLoad), lw));
        Hw.Next(XStore, Hw.Mux(wait, Hw.Q(XStore), sw));
        Hw.Next(XBranch, Hw.Mux(wait, Hw.Q(XBranch), br));
        Hw.Next(XNe, Hw.Mux(wait, Hw.Q(XNe), ne));
        Hw.Next(XBad, Hw.Mux(wait, Hw.Q(XBad), ~legal));

        var hold = wait | hazard;
        var issue = Hw.Read(Present) & ~taken;
        var next = Hw.Mux(Hw.Read(Present), Hw.Q(PC) + Hw.U<W32>(4), Hw.Q(PC));
        var select = Hw.Mux(taken, target, next);
        Hw.Next(PC, Hw.Mux(reset, z, Hw.Mux(stop | hold, Hw.Q(PC), select)));
        Hw.Next(R, ~stop & Hw.Mux(hold, Hw.Q(R), issue));
        Hw.Next(RWord, Hw.Mux(hold, word, Hw.Read(Instruction)));
        Hw.Next(RAddr, Hw.Mux(hold, Hw.Q(RAddr), Hw.Q(PC)));
    }
}
