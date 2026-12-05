using CSharpHDL;

namespace Book.ResetRelease.Target;

[Module]
public sealed class Hardware {
    public Input<Logic4> ClockA, ClockB, ResetN;
    public Output<Logic4> FirstA, ResetAN, FirstB, ResetBN;

    [Initial("0")]
    [AsyncResetValue("0")]
    private Register<Logic4> A1, A2, B1, B2;

    [Clocked(nameof(ClockA), Domain = "a", AsynchronousReset = nameof(ResetN),
        ActiveLowReset = true)]
    public void ReleaseA() {
        Hw.Next(A1, Logic4.One);
        Hw.Next(A2, Hw.Q(A1));
    }

    [Clocked(nameof(ClockB), Domain = "b", AsynchronousReset = nameof(ResetN),
        ActiveLowReset = true)]
    public void ReleaseB() {
        Hw.Next(B1, Logic4.One);
        Hw.Next(B2, Hw.Q(B1));
    }

    [Combinational]
    public void Observe() {
        Hw.Drive(FirstA, Hw.Q(A1));
        Hw.Drive(ResetAN, Hw.Q(A2));
        Hw.Drive(FirstB, Hw.Q(B1));
        Hw.Drive(ResetBN, Hw.Q(B2));
    }
}
