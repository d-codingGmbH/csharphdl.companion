using CSharpHDL;
using BookWidths;

namespace Book.EX106;

[Module]
public sealed class Hardware {
    public Input<Bits<W12>> Packed;
    public Output<Bits<W4>> Channel0, Channel1, Channel2;
    public Output<Bits<W12>> Repacked;

    [Combinational]
    public void Map() {
        var c0 = Hw.To<W4>.Slice(Hw.Read(Packed), 3, 0);
        var c1 = Hw.To<W4>.Slice(Hw.Read(Packed), 7, 4);
        var c2 = Hw.To<W4>.Slice(Hw.Read(Packed), 11, 8);
        Hw.Drive(Channel0, c0);
        Hw.Drive(Channel1, c1);
        Hw.Drive(Channel2, c2);
        Hw.Drive(Repacked, Hw.To<W12>.Concat(c2, Hw.To<W8>.Concat(c1, c0)));
    }
}
