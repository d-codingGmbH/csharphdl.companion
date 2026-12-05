using CSharpHDL;
using BookWidths;

namespace Book.EX051;

[Module]
public sealed class Hardware {
    public const int Count = 5;
    public Input<Logic4> Enable;
    public Input<Bits<W3>> Index;
    [HardwareArray(Count)] public Input<Bits<W8>>[] Data;
    public Output<Logic4> Valid;
    public Output<Bits<W8>> Selected;
    public Output<Bits<W5>> Mask;

    [Combinational]
    public void Evaluate() {
        var selected = Hw.U<W8>(0);
        var mask = Hw.U<W5>(0);
        for (int i = 0; i < Count; i += 1) {
            var hit = Hw.And(Hw.Read(Enable), Hw.Equal(Hw.Read(Index),
                Hw.U<W3>((ulong)i)));
            selected = Hw.Mux(hit, Hw.Read(Data[i]), selected);
            mask = Hw.Mux(hit, Hw.ShiftLeft(Hw.U<W5>(1), i), mask);
        }
        Hw.Drive(Selected, selected);
        Hw.Drive(Mask, mask);
        Hw.Drive(Valid, ~Hw.Equal(mask, Hw.U<W5>(0)));
    }
}
