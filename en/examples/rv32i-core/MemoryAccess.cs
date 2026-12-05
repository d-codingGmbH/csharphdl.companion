using CSharpHDL;
using BookWidths;

namespace Book.LP02;

[BitWidth(29)] public readonly struct W29 : IWidth { }

[Module]
public sealed class MemoryAccess {
    // Size: 0 = byte, 1 = halfword, 2 = word; 3 is not a request.
    public Input<Bits<W2>> Size;
    public Input<Logic4> Store, Signed;
    public Input<Bits<W32>> Base, WriteData, ReadWord;
    public Input<Bits<W12>> Offset;
    public Output<Bits<W32>> Address, Aligned, Positioned, Loaded;
    public Output<Bits<W4>> Mask;
    public Output<Logic4> Misaligned, AccessFault, Request;

    [Combinational]
    public void Evaluate() {
        var size = Hw.Read(Size);
        var address = Hw.Read(Base) +
            Hw.AsUnsigned(Hw.To<W32>.SignExtend(Hw.AsSigned(Hw.Read(Offset))));
        var half = Hw.Equal(size, Hw.U<W2>(1));
        var word = Hw.Equal(size, Hw.U<W2>(2));
        var invalid = Hw.Equal(size, Hw.U<W2>(3));
        var misaligned = half & ~Hw.Equal(address & Hw.U<W32>(1),
            Hw.U<W32>(0)) | word & ~Hw.Equal(address & Hw.U<W32>(3),
            Hw.U<W32>(0));
        var extra = Hw.Mux(word, Hw.U<W33>(3), Hw.Mux(half, Hw.U<W33>(1), Hw.U<W33>(0)));
        var end = Hw.To<W33>.ZeroExtend(address) + extra;
        var high = Hw.To<W16>.Slice(address, 31, 16);
        var endHigh = Hw.To<W17>.Slice(end, 32, 16);
        var rom = ~Hw.Read(Store) & (Hw.Equal(high, Hw.U<W16>(0)) &
            Hw.Equal(endHigh, Hw.U<W17>(0)));
        var ram = Hw.Equal(high, Hw.U<W16>(4096)) & Hw.Equal(endHigh,
            Hw.U<W17>(4096));
        // MMIO-1 extends the base ROM/RAM profile with exactly four words.
        var mmio = Hw.Equal(address & Hw.U<W32>(0xfffffff0),
            Hw.U<W32>(0x20000000)) & Hw.Equal(Hw.To<W29>.Slice(end, 32, 4),
            Hw.U<W29>(0x02000000));
        var allowed = ~invalid & (mmio | (rom | ram));
        Hw.Drive(Misaligned, misaligned);
        Hw.Drive(AccessFault, ~misaligned & ~allowed);
        Hw.Drive(Request, ~misaligned & allowed);
        Hw.Drive(Address, address);
        Hw.Drive(Aligned, address & Hw.U<W32>(0xfffffffc));
        var lane = Hw.To<W2>.Truncate(address);
        var count = Hw.ShiftLeft(Hw.To<W5>.ZeroExtend(lane), 3);
        var mask = Hw.Mux(word, Hw.U<W4>(15), Hw.Mux(half, Hw.U<W4>(3), Hw.U<W4>(1)));
        Hw.Drive(Mask, Hw.ShiftLeft(mask, lane));
        var dataMask = Hw.Mux(word, Hw.U<W32>(0xffffffff), Hw.Mux(half, Hw.U<W32>(65535),
            Hw.U<W32>(255)));
        Hw.Drive(Positioned, Hw.ShiftLeft(Hw.Read(WriteData) & dataMask, count));
        var selected = Hw.LogicalShiftRight(Hw.Read(ReadWord), count);
        var byteValue = Hw.To<W8>.Truncate(selected);
        var halfValue = Hw.To<W16>.Truncate(selected);
        var byteResult = Hw.Mux(Hw.Read(Signed),
            Hw.AsUnsigned(Hw.To<W32>.SignExtend(Hw.AsSigned(byteValue))),
            Hw.To<W32>.ZeroExtend(byteValue));
        var halfResult = Hw.Mux(Hw.Read(Signed),
            Hw.AsUnsigned(Hw.To<W32>.SignExtend(Hw.AsSigned(halfValue))),
            Hw.To<W32>.ZeroExtend(halfValue));
        Hw.Drive(Loaded, Hw.Mux(word, selected, Hw.Mux(half, halfResult, byteResult)));
    }
}
