using CSharpHDL;
using BookWidths;

namespace Book.EX010;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock;
    [Initial("0")] public Register<Logic4> A;
    [Initial("0")] public Register<Logic4> B;
    public Output<Logic4> Y;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(A, Logic4.One);
        Hw.Next(B, Hw.Q(A));
    }

    [Combinational] public void Observe() => Hw.Drive(Y, Hw.Q(A) ^ Hw.Q(B));
}
