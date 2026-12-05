using CSharpHDL;
using BookWidths;

namespace Book.EX094;

[Module]
public sealed class Hardware {
    public const int Collision = 0; // 0 = read-first, 1 = write-first, 2 = no-change
    public Input<Logic4> Clock, Reset, ReadEnable, WriteEnable;
    public Input<Bits<W2>> ReadAddress, WriteAddress, Mask;
    public Input<Bits<W8>> WriteData;
    [HardwareArray(4)]
    [Initial("00000000")]
    public Register<Bits<W8>>[] Words;
    [Initial("00000000")] public Register<Bits<W8>> ReadQ;
    public Output<Bits<W8>> Output;

    [Combinational] public void Observe() => Hw.Drive(Output, Hw.Q(ReadQ));

    [Clocked(nameof(Clock))]
    public void Tick() {
        var old = Hw.U<W8>(0);
        var merged = Hw.U<W8>(0);
        var write = Hw.Read(WriteEnable) & ~Hw.Equal(Hw.Read(Mask),
            Hw.U<W2>(0));
        for (int i = 0; i < 4; i += 1) {
            var word = Hw.Q(Words[i]);
            var low = Hw.Mux(Hw.Equal(Hw.And(Hw.Read(Mask), Hw.U<W2>(1)), Hw.U<W2>(1)),
                Hw.To<W4>.Slice(Hw.Read(WriteData), 3, 0), Hw.To<W4>.Slice(word, 3, 0));
            var high = Hw.Mux(Hw.Equal(Hw.And(Hw.Read(Mask), Hw.U<W2>(2)), Hw.U<W2>(2)),
                Hw.To<W4>.Slice(Hw.Read(WriteData), 7, 4), Hw.To<W4>.Slice(word, 7, 4));
            var update = Hw.To<W8>.Concat(high, low);
            var hit = Hw.Equal(Hw.Read(WriteAddress), Hw.U<W2>((ulong)i));
            Hw.Next(Words[i], Hw.Mux(Hw.And(Hw.Not(Hw.Read(Reset)), Hw.And(write, hit)),
                update, word));
            old = Hw.Mux(Hw.Equal(Hw.Read(ReadAddress), Hw.U<W2>((ulong)i)), word, old);
            merged = Hw.Mux(hit, update, merged);
        }
        var collision = write & Hw.Equal(Hw.Read(ReadAddress),
            Hw.Read(WriteAddress));
        var result = old;
        if (Collision == 1) result = Hw.Mux(collision, merged, old);
        if (Collision == 2) result = Hw.Mux(collision, Hw.Q(ReadQ), old);
        Hw.Next(ReadQ, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0), Hw.Mux(Hw.Read(ReadEnable),
            result, Hw.Q(ReadQ))));
    }
}
