using CSharpHDL;
using BookWidths;

namespace Book.EX167;

[Module]
public sealed class ClearEight {
    public Input<Logic4> Clock, Reset, ReadEnable, WriteEnable;
    public Input<Bits<W3>> ReadAddress, WriteAddress;
    public Input<Bits<W8>> WriteData;
    public Output<Bits<W8>> Value;
    [HardwareArray(8)]
    [Initial("00000000")]
    public Register<Bits<W8>>[] Words;
    [Initial("00000000")]
    public Register<Bits<W8>> ReadQ;

    [Combinational]
    public void Observe() {
        Hw.Drive(Value, Hw.Q(ReadQ));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var zero = Hw.U<W8>(0);
        var reset = Hw.Read(Reset);
        var result = Hw.Q(ReadQ);
        for (int i = 0; i < 8; i += 1) {
            var a = Hw.U<W3>((ulong)i);
            var rd = Hw.And(Hw.Read(ReadEnable), Hw.Equal(Hw.Read(ReadAddress), a));
            var wr = Hw.And(Hw.Read(WriteEnable), Hw.Equal(Hw.Read(WriteAddress), a));
            result = Hw.Mux(rd, Hw.Q(Words[i]), result);
            Hw.Next(Words[i], Hw.Mux(reset, zero,
                Hw.Mux(wr, Hw.Read(WriteData), Hw.Q(Words[i]))));
        }
        Hw.Next(ReadQ, Hw.Mux(reset, zero, result));
    }
}
