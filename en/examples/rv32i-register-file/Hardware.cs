using CSharpHDL;
using BookWidths;

namespace Book.EX117;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, WriteEnable;
    public Input<Bits<W5>> ReadAddress1, ReadAddress2, WriteAddress;
    public Input<Bits<W32>> WriteData;
    public Output<Bits<W32>> ReadData1, ReadData2;
    [HardwareArray(32)]
    [Initial("00000000000000000000000000000000")]
    public Register<Bits<W32>>[] Words;

    [Combinational]
    public void Read() {
        var a = Hw.U<W32>(0);
        var b = Hw.U<W32>(0);
        for (int i = 0; i < 32; i += 1) {
            a = Hw.Mux(Hw.Equal(Hw.Read(ReadAddress1), Hw.U<W5>((ulong)i)),
                Hw.Q(Words[i]), a);
            b = Hw.Mux(Hw.Equal(Hw.Read(ReadAddress2), Hw.U<W5>((ulong)i)),
                Hw.Q(Words[i]), b);
        }
        Hw.Drive(ReadData1, a);
        Hw.Drive(ReadData2, b);
    }

    [Clocked(nameof(Clock))]
    public void Write() {
        for (int i = 0; i < 32; i += 1)
            Hw.Next(Words[i], Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0),
                Hw.Mux(Hw.And(Hw.Read(WriteEnable),
                Hw.And(Hw.Not(Hw.Equal(Hw.Read(WriteAddress), Hw.U<W5>(0))),
                Hw.Equal(Hw.Read(WriteAddress), Hw.U<W5>((ulong)i)))), Hw.Read(WriteData),
                Hw.Q(Words[i]))));
    }
}
