using CSharpHDL;
using BookWidths;

namespace Book.EX088;

[Module]
public sealed class Hardware {
    public Input<Logic4> V, Convert;
    [Initial("0")] public Output<Logic2> Binary;
    public Output<Logic4> Y;

    [Combinational]
    public void Boundary() {
        if (Hw.Is1(Hw.Read(Convert)))
            Hw.Drive(Binary, Hw.Boundary.Logic4ToBinary(Hw.Read(V), "input.binary",
                BoundaryMode.Strict));
        else Hw.Drive(Binary, Logic2.Zero);
    }

    [Combinational]
    public void Evaluate() {
        if (Hw.Is1(Hw.Equal(Hw.Read(V), Logic4.Zero))) Hw.Drive(Y, Logic4.One);
        else Hw.Drive(Y, Logic4.Zero);
    }
}
