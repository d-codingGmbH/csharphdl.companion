using CSharpHDL;
using BookWidths;

namespace Book.EX050;

[Module]
public sealed class Hardware {
    public const bool WriteFirst = false;
    public Input<Logic4> Clock, Reset, ReadEnable, WriteEnable;
    public Input<Bits<W2>> ReadAddress, WriteAddress;
    public Input<Bits<W8>> WriteData;
    [HardwareArray(3)]
    [Initial("00000000")]
    public Register<Bits<W8>>[] Words;
    [Initial("00000000")] public Register<Bits<W8>> ReadQ;
    [Initial("0")] public Register<Logic4> OutValid;

    [Clocked(nameof(Clock))]
    public void Tick() {
        var readOk = Hw.Read(ReadEnable) & ~Hw.Equal(Hw.Read(ReadAddress),
            Hw.U<W2>(3));
        var writeOk = Hw.Read(WriteEnable) & ~Hw.Equal(Hw.Read(WriteAddress),
            Hw.U<W2>(3));
        var value = Hw.Q(ReadQ);
        for (int i = 0; i < 3; i += 1) {
            value = Hw.Mux(Hw.Equal(Hw.Read(ReadAddress), Hw.U<W2>((ulong)i)),
                Hw.Q(Words[i]), value);
            Hw.Next(Words[i], Hw.Mux(Hw.And(Hw.Not(Hw.Read(Reset)),
                Hw.And(writeOk, Hw.Equal(Hw.Read(WriteAddress), Hw.U<W2>((ulong)i)))),
                Hw.Read(WriteData), Hw.Q(Words[i])));
        }
        if (WriteFirst) value = Hw.Mux(writeOk & Hw.Equal(Hw.Read(ReadAddress),
            Hw.Read(WriteAddress)), Hw.Read(WriteData), value);
        Hw.Next(ReadQ, Hw.Mux(~Hw.Read(Reset) & readOk, value,
            Hw.Q(ReadQ)));
        Hw.Next(OutValid, ~Hw.Read(Reset) & readOk);
    }
}
