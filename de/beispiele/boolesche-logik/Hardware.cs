using CSharpHDL;
using BookWidths;

namespace Book.EX034;

[Module]
public sealed class Hardware {
    public Input<Logic4> A, B, C;
    public Output<Logic4> F, G;

    [Combinational]
    public void Evaluate() {
        Hw.Drive(F, Hw.Read(C) | Hw.Read(A) & Hw.Read(B));
        Hw.Drive(G, ~Hw.Read(C) | ~Hw.Read(A) & Hw.Read(B));
    }
}
