using CSharpHDL;
using BookWidths;

namespace Book.EX042;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Load, Enable;
    public Input<Bits<W2>> X, Y;
    [Initial("00")] public Register<Bits<W2>> A;
    [Initial("00")] public Register<Bits<W2>> B;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(A, Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), Hw.Mux(Hw.Read(Load), Hw.Read(X),
            Hw.Mux(Hw.Read(Enable), Hw.Q(B), Hw.Q(A)))));
        Hw.Next(B, Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), Hw.Mux(Hw.Read(Load), Hw.Read(Y),
            Hw.Mux(Hw.Read(Enable), Hw.Q(A), Hw.Q(B)))));
    }
}
