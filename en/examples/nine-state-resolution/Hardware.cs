using CSharpHDL;
using BookWidths;

namespace Book.EX110;

[Module]
public sealed class Hardware {
    public Input<StdLogic9> A, B;
    public Resolved<StdLogic9> Net;
    [DriverFor(nameof(Net))]
    [Initial("Z")]
    public Driver<StdLogic9> First, Second;
    public Output<StdLogic9> Result, And;

    [Combinational] public void DriveFirst() => Hw.Drive(First, Hw.Read(A));

    [Combinational] public void DriveSecond() => Hw.Drive(Second, Hw.Read(B));

    [Combinational]
    public void Observe() {
        Hw.Drive(Result, Hw.Read(Net));
        Hw.Drive(And, Hw.Read(A) & Hw.Read(B));
    }
}
