using CSharpHDL;
using BookWidths;

namespace Book.LP02;

[Module]
public sealed class InstructionControl {
    public Input<Bits<W6>> Operation;
    public Input<Bits<W32>> A, B;
    public Input<SignedBits<W32>> ImmediateI, ImmediateS, ImmediateB, ImmediateJ;
    public Output<Bits<W4>> AluOperation;
    public Output<Bits<W32>> AluA, AluB, FlowImmediate;
    public Output<Bits<W3>> FlowOperation;
    public Output<Bits<W2>> Size;
    public Output<Bits<W12>> Offset;
    public Output<Logic4> IsMemory, IsLoad, IsStore, IsControlFlow, WritesRegister,
        SignedLoad;

    [Combinational]
    public void Decode() {
        var op = Hw.Read(Operation);
        var immediate = Hw.Equal(op, Hw.U<W6>(19)) |
            Hw.Equal(op, Hw.U<W6>(20)) | (Hw.Equal(op, Hw.U<W6>(21)) |
            Hw.Equal(op, Hw.U<W6>(22))) | (Hw.Equal(op, Hw.U<W6>(23)) |
            Hw.Equal(op, Hw.U<W6>(24)) | (Hw.Equal(op, Hw.U<W6>(25)) |
            Hw.Equal(op, Hw.U<W6>(26)))) | Hw.Equal(op, Hw.U<W6>(27));
        var load = Hw.Equal(op, Hw.U<W6>(11)) |
            Hw.Equal(op, Hw.U<W6>(12)) | (Hw.Equal(op, Hw.U<W6>(13)) |
            Hw.Equal(op, Hw.U<W6>(14))) | Hw.Equal(op, Hw.U<W6>(15));
        var store = Hw.Equal(op, Hw.U<W6>(16)) | Hw.Equal(op, Hw.U<W6>(17)) |
            Hw.Equal(op, Hw.U<W6>(18));
        Hw.Drive(IsLoad, load);
        Hw.Drive(IsStore, store);
        Hw.Drive(IsMemory, load | store);
        Hw.Drive(IsControlFlow, Hw.Equal(op, Hw.U<W6>(3)) |
            Hw.Equal(op, Hw.U<W6>(4)) | (Hw.Equal(op, Hw.U<W6>(5)) |
            Hw.Equal(op, Hw.U<W6>(6))) | (Hw.Equal(op, Hw.U<W6>(7)) |
            Hw.Equal(op, Hw.U<W6>(8)) | (Hw.Equal(op, Hw.U<W6>(9)) |
            Hw.Equal(op, Hw.U<W6>(10)))));
        Hw.Drive(WritesRegister, Hw.Equal(op, Hw.U<W6>(1)) |
            Hw.Equal(op, Hw.U<W6>(2)) | (Hw.Equal(op, Hw.U<W6>(3)) |
            Hw.Equal(op, Hw.U<W6>(4))) | (Hw.Equal(op, Hw.U<W6>(11)) |
            Hw.Equal(op, Hw.U<W6>(12)) | (Hw.Equal(op, Hw.U<W6>(13)) |
            Hw.Equal(op, Hw.U<W6>(14)))) | (Hw.Equal(op, Hw.U<W6>(15)) |
            Hw.Equal(op, Hw.U<W6>(19)) | (Hw.Equal(op, Hw.U<W6>(20)) |
            Hw.Equal(op, Hw.U<W6>(21))) | (Hw.Equal(op, Hw.U<W6>(22)) |
            Hw.Equal(op, Hw.U<W6>(23)) | (Hw.Equal(op, Hw.U<W6>(24)) |
            Hw.Equal(op, Hw.U<W6>(25))))) | (Hw.Equal(op,
            Hw.U<W6>(26)) | Hw.Equal(op, Hw.U<W6>(27)) | (Hw.Equal(op, Hw.U<W6>(28)) |
            Hw.Equal(op, Hw.U<W6>(29))) | (Hw.Equal(op, Hw.U<W6>(30)) |
            Hw.Equal(op, Hw.U<W6>(31)) | (Hw.Equal(op, Hw.U<W6>(32)) |
            Hw.Equal(op, Hw.U<W6>(33)))) | (Hw.Equal(op, Hw.U<W6>(34)) |
            Hw.Equal(op, Hw.U<W6>(35)) | (Hw.Equal(op, Hw.U<W6>(36)) |
            Hw.Equal(op, Hw.U<W6>(37))))));
        Hw.Drive(SignedLoad, Hw.Equal(op, Hw.U<W6>(11)) |
            Hw.Equal(op, Hw.U<W6>(12)));
        Hw.Drive(AluA, Hw.Read(A));
        Hw.Drive(AluB, Hw.Mux(immediate, Hw.AsUnsigned(Hw.Read(ImmediateI)), Hw.Read(B)));
        var alu = Hw.U<W4>(0);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(29)), Hw.U<W4>(1), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(24)) | Hw.Equal(op, Hw.U<W6>(37)),
            Hw.U<W4>(2), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(23)) | Hw.Equal(op, Hw.U<W6>(36)),
            Hw.U<W4>(3), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(22)) | Hw.Equal(op, Hw.U<W6>(33)),
            Hw.U<W4>(4), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(20)) | Hw.Equal(op, Hw.U<W6>(31)),
            Hw.U<W4>(5), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(21)) | Hw.Equal(op, Hw.U<W6>(32)),
            Hw.U<W4>(6), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(25)) | Hw.Equal(op, Hw.U<W6>(30)),
            Hw.U<W4>(7), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(26)) | Hw.Equal(op, Hw.U<W6>(34)),
            Hw.U<W4>(8), alu);
        alu = Hw.Mux(Hw.Equal(op, Hw.U<W6>(27)) | Hw.Equal(op, Hw.U<W6>(35)),
            Hw.U<W4>(9), alu);
        Hw.Drive(AluOperation, alu);
        var flow = Hw.U<W3>(0);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(6)), Hw.U<W3>(1), flow);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(7)), Hw.U<W3>(2), flow);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(8)), Hw.U<W3>(3), flow);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(9)), Hw.U<W3>(4), flow);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(10)), Hw.U<W3>(5), flow);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(3)), Hw.U<W3>(6), flow);
        flow = Hw.Mux(Hw.Equal(op, Hw.U<W6>(4)), Hw.U<W3>(7), flow);
        Hw.Drive(FlowOperation, flow);
        var displacement = Hw.AsUnsigned(Hw.Read(ImmediateI));
        displacement = Hw.Mux(Hw.Equal(op, Hw.U<W6>(5)) |
            Hw.Equal(op, Hw.U<W6>(6)) | (Hw.Equal(op, Hw.U<W6>(7)) |
            Hw.Equal(op, Hw.U<W6>(8))) | (Hw.Equal(op, Hw.U<W6>(9)) |
            Hw.Equal(op, Hw.U<W6>(10))), Hw.AsUnsigned(Hw.Read(ImmediateB)),
            displacement);
        displacement = Hw.Mux(Hw.Equal(op, Hw.U<W6>(3)),
            Hw.AsUnsigned(Hw.Read(ImmediateJ)), displacement);
        Hw.Drive(FlowImmediate, displacement);
        var size = Hw.U<W2>(0);
        size = Hw.Mux(Hw.Equal(op, Hw.U<W6>(12)) | Hw.Equal(op, Hw.U<W6>(15)) |
            Hw.Equal(op, Hw.U<W6>(17)), Hw.U<W2>(1), size);
        size = Hw.Mux(Hw.Equal(op, Hw.U<W6>(13)) | Hw.Equal(op, Hw.U<W6>(18)),
            Hw.U<W2>(2), size);
        Hw.Drive(Size, size);
        Hw.Drive(Offset, Hw.To<W12>.Truncate(Hw.AsUnsigned(Hw.Mux(store,
            Hw.Read(ImmediateS), Hw.Read(ImmediateI)))));
    }
}
