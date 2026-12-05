using CSharpHDL;
using BookWidths;

namespace Book.EX041;

[Module]
public sealed class Hardware {
    public Input<Logic4> A, B;
    public Resolved<Logic4> Net;
    [DriverFor(nameof(Net))]
    [Initial("Z")]
    public Driver<Logic4> First, Second;
    public Output<Logic4> Result, And;

    [Combinational] public void DriveFirst() => Hw.Drive(First, Hw.Read(A));

    [Combinational] public void DriveSecond() => Hw.Drive(Second, Hw.Read(B));

    [Combinational]
    public void Observe() {
        Hw.Drive(Result, Hw.Read(Net));
        Hw.Drive(And, Hw.Read(A) & Hw.Read(B));
    }
}
