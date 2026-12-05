using CSharpHDL;
using BookWidths;

namespace Book.EX009;

[Module]
public sealed class Hardware {
    public Input<Bits<W12>> X;
    public Output<Bits<W12>> Y;

    [Combinational] public void Evaluate() => Hw.Drive(Y, ~Hw.Read(X));
}
