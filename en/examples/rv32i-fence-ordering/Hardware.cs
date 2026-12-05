using CSharpHDL;
using BookWidths;

namespace Book.EX125;

[Module]
public sealed class Hardware {
    public Input<Bits<W4>> Predecessors, Successors, Pending;
    public Output<Logic4> Complete;

    [Combinational]
    public void Check() {
        var emptySuccessors = Hw.Equal(Hw.Read(Successors), Hw.U<W4>(0));
        var noSelectedPending = Hw.Equal(Hw.Read(Predecessors) & Hw.Read(Pending),
            Hw.U<W4>(0));
        Hw.Drive(Complete, emptySuccessors | noSelectedPending);
    }
}
