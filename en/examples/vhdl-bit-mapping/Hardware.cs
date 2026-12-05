using CSharpHDL;
using BookWidths;

namespace Book.EX084;

[Module]
public sealed class Hardware {
    public Input<Bits<W8>> D;
    public Output<Bits<W8>> Positional, WrongEqualIndex;

    [Combinational]
    public void Evaluate() {
        Hw.Drive(Positional, Hw.Read(D));
        Hw.Drive(WrongEqualIndex,
            Hw.To<W8>.Concat(Hw.To<W4>.Concat(Hw.To<W2>.Concat(Hw.To<W1>.Slice(Hw.Read(D),
            0, 0), Hw.To<W1>.Slice(Hw.Read(D), 1, 1)),
            Hw.To<W2>.Concat(Hw.To<W1>.Slice(Hw.Read(D), 2, 2),
            Hw.To<W1>.Slice(Hw.Read(D), 3, 3))),
            Hw.To<W4>.Concat(Hw.To<W2>.Concat(Hw.To<W1>.Slice(Hw.Read(D), 4, 4),
            Hw.To<W1>.Slice(Hw.Read(D), 5, 5)),
            Hw.To<W2>.Concat(Hw.To<W1>.Slice(Hw.Read(D), 6, 6),
            Hw.To<W1>.Slice(Hw.Read(D), 7, 7)))));
    }
}
