using CSharpHDL;
using BookWidths;

namespace Book.EX072;

[Module]
public sealed class Hardware {
    public Input<Logic4> A, Enable;
    public Output<Logic4> Original, Specialized;

    [Combinational]
    public void Evaluate() {
        Hw.Drive(Original, Hw.Mux(Hw.Read(Enable), ~Hw.Read(A), Logic4.Zero));
        Hw.Drive(Specialized, ~Hw.Read(A));
    }
}
