using CSharpHDL;
using BookWidths;

namespace Book.EX070;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, ReadEnable, WriteEnable;
    public Input<Bits<W2>> ReadAddress, WriteAddress;
    public Input<Bits<W8>> WriteData;
    [HardwareArray(4)]
    [Initial("00000000")]
    public Register<Bits<W8>>[] Words;
    [Initial("00000000")] public Register<Bits<W8>> Q;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var old = Hw.Q(Q);
        for (int i = 0; i < 4; i += 1) {
            old = Hw.Mux(Hw.Equal(Hw.Read(ReadAddress), Hw.U<W2>((ulong)i)),
                Hw.Q(Words[i]), old);
            Hw.Next(Words[i], Hw.Mux(Hw.And(Hw.Not(Hw.Read(Reset)),
                Hw.And(Hw.Read(WriteEnable), Hw.Equal(Hw.Read(WriteAddress),
                Hw.U<W2>((ulong)i)))), Hw.Read(WriteData), Hw.Q(Words[i])));
        }
        Hw.Next(Q, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0), Hw.Mux(Hw.Read(ReadEnable),
            old, Hw.Q(Q))));
    }
}
