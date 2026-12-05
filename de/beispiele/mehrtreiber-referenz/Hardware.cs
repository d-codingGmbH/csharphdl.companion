using CSharpHDL;
using BookWidths;

namespace Book.EX113;

[Module]
public sealed class Hardware {
    public Input<StdLogic9> A, B, C;
    public Resolved<StdLogic9> Net;
    [DriverFor(nameof(Net))]
    [Initial("Z")]
    public Driver<StdLogic9> First, Second, Third;
    public Output<StdLogic9> Raw;
    public Output<Logic4> Four;

    [Combinational] public void Contribute() => Hw.Drive(First, Hw.Read(A));

    [Combinational] public void ContributeSecond() => Hw.Drive(Second, Hw.Read(B));

    [Combinational] public void ContributeThird() => Hw.Drive(Third, Hw.Read(C));

    [Combinational]
    public void Observe() {
        Hw.Drive(Raw, Hw.Read(Net));
        Hw.Drive(Four, Hw.Boundary.StdLogic9ToLogic4(Hw.Read(Net), "nine.to.four",
            BoundaryMode.Lossy));
    }
}
