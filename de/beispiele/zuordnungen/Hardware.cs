using CSharpHDL;
using BookWidths;

namespace Book.EX043;

[Module]
public sealed class Hardware {
    public Input<Logic4> Select, A, B;
    public Output<Logic4> Y;

    [Combinational]
    public void Evaluate() {
        var y = Hw.Read(A);
        if (Hw.Is1(Hw.Read(Select))) y = Hw.Read(B);
        Hw.Drive(Y, y);
    }
}
