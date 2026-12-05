using CSharpHDL;
using BookWidths;

namespace Book.LP02;

[Module]
public sealed class Execution {
    public Input<Bits<W6>> Operation;
    public Input<Bits<W32>> PC, AluResult, UpperImmediate, FlowNextPC, FlowTarget, Link,
        MemoryAddress;
    public Input<Logic4> IsControlFlow, IsMemory, IsLoad, FlowMisaligned,
        MemoryMisaligned, MemoryAccessFault;
    public Output<Bits<W32>> Result, NextPC, FaultAddress;
    public Output<Bits<W4>> Cause;
    public Output<Logic4> HasFaultAddress;

    [Combinational]
    public void Select() {
        var op = Hw.Read(Operation);
        var result = Hw.Read(AluResult);
        result = Hw.Mux(Hw.Equal(op, Hw.U<W6>(1)), Hw.Read(UpperImmediate), result);
        result = Hw.Mux(Hw.Equal(op, Hw.U<W6>(2)), Hw.Read(PC) +
            Hw.Read(UpperImmediate), result);
        var jump = Hw.Equal(op, Hw.U<W6>(3)) | Hw.Equal(op, Hw.U<W6>(4));
        Hw.Drive(Result, Hw.Mux(jump, Hw.Read(Link), result));
        Hw.Drive(NextPC, Hw.Mux(Hw.Read(IsControlFlow), Hw.Read(FlowNextPC),
            Hw.Read(PC) + Hw.U<W32>(4)));
        var memory = Hw.Read(IsMemory);
        var flowError = Hw.Read(IsControlFlow) & Hw.Read(FlowMisaligned);
        var memoryError = memory & (Hw.Read(MemoryMisaligned) |
            Hw.Read(MemoryAccessFault));
        var cause = Hw.U<W4>(0);
        cause = Hw.Mux(memory & Hw.Read(MemoryAccessFault),
            Hw.Mux(Hw.Read(IsLoad), Hw.U<W4>(6), Hw.U<W4>(8)), cause);
        cause = Hw.Mux(memory & Hw.Read(MemoryMisaligned),
            Hw.Mux(Hw.Read(IsLoad), Hw.U<W4>(5), Hw.U<W4>(7)), cause);
        cause = Hw.Mux(flowError, Hw.U<W4>(1), cause);
        cause = Hw.Mux(Hw.Equal(op, Hw.U<W6>(40)), Hw.U<W4>(4), cause);
        cause = Hw.Mux(Hw.Equal(op, Hw.U<W6>(39)), Hw.U<W4>(9), cause);
        cause = Hw.Mux(Hw.Equal(op, Hw.U<W6>(0)), Hw.U<W4>(3), cause);
        Hw.Drive(Cause, cause);
        Hw.Drive(HasFaultAddress, flowError | memoryError);
        Hw.Drive(FaultAddress, Hw.Mux(flowError, Hw.Read(FlowTarget),
            Hw.Mux(memoryError, Hw.Read(MemoryAddress), Hw.U<W32>(0))));
    }
}
