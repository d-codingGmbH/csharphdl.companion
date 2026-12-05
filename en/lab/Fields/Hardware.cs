#nullable disable
using CSharpHDL;

namespace Book.Lab;

[BitWidth(2)]
public readonly struct PairWidth : IWidth { }

[Module]
public sealed class FieldUnit {
    public Input<Bits<W4>> Data;
    public Input<Bits<PairWidth>> Offset;
    public Input<Bits<W8>> A, B;
    public Input<Logic4> Incoming;
    public Output<Logic4> Selected, AllSet, AnySet, Odd, Carry, Borrow;
    public Output<Bits<PairWidth>> Pair;
    public Output<Bits<W8>> Sum, Diff;

    [Combinational]
    public void Evaluate() {
        var word = Hw.Read(Data);
        var low = Hw.Read(Offset);
        Hw.Drive(Selected, Hw.BitAt(word, low));
        Hw.Drive(Pair, Hw.To<PairWidth>.SliceAt(word, low));
        Hw.Drive(AllSet, Hw.ReduceAnd(word));
        Hw.Drive(AnySet, Hw.ReduceOr(word));
        Hw.Drive(Odd, Hw.ReduceXor(word));
        var a = Hw.Read(A);
        var b = Hw.Read(B);
        var k = Hw.Read(Incoming);
        Hw.Drive(Sum, Hw.AddCarryIn(a, b, k));
        Hw.Drive(Carry, Hw.CarryOut(a, b, k));
        Hw.Drive(Diff, Hw.SubtractBorrowIn(a, b, k));
        Hw.Drive(Borrow, Hw.BorrowOut(a, b, k));
    }
}
