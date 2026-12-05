using CSharpHDL;
using BookWidths;

namespace Book.EX002;

[Module]
public sealed class Hardware {
    public Input<Logic4> Select, A, B;
    public Output<Logic4> Y;

    [Combinational]
    public void Evaluate() => Hw.Drive(Y, Hw.Mux(Hw.Read(Select), Hw.Read(B),
        Hw.Read(A)));
}
