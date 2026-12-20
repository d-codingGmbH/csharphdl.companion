using CSharpHDL;
using BookWidths;

namespace Book.EX205;

[BitWidth(26)]
public readonly struct W26 : IWidth { }

[Module]
public sealed class CacheControl {
    public Input<Bits<W32>> Address;
    public Input<Bits<W26>> StoredTag;
    public Input<Logic4> Request, Write, Valid, Dirty;
    public Input<Logic4> WriteAllocate, WriteThrough;
    public Output<Bits<W26>> Tag;
    public Output<Bits<W2>> Index, Word;
    public Output<Bits<W32>> VictimBase, FillBase;
    public Output<Logic4> Hit, Bypass, Writeback, Allocate, WriteWord;
    public Output<Logic4> DirtyAfter;

    [Combinational]
    public void Decide() {
        var address = Hw.Read(Address);
        var tag = Hw.To<W26>.Slice(address, 31, 6);
        var old = Hw.Read(StoredTag);
        var slot = Hw.To<W6>.Slice(address, 5, 0) & Hw.U<W6>(48);
        Hw.Drive(Tag, tag);
        Hw.Drive(Index, Hw.To<W2>.Slice(address, 5, 4));
        Hw.Drive(Word, Hw.To<W2>.Slice(address, 3, 2));
        Hw.Drive(VictimBase, Hw.To<W32>.Concat(old, slot));
        Hw.Drive(FillBase, address & Hw.U<W32>(0xfffffff0));

        var valid = Hw.Read(Valid);
        var dirty = valid & Hw.Read(Dirty);
        var store = Hw.Read(Request) & Hw.Read(Write);
        var through = Hw.Read(WriteThrough);
        var hit = Hw.Read(Request) & valid & Hw.Equal(tag, old);
        var miss = Hw.Read(Request) & ~hit;
        var bypass = miss & store & ~Hw.Read(WriteAllocate);
        var fill = miss & ~bypass;
        Hw.Drive(Hit, hit);
        Hw.Drive(Bypass, bypass);

        // Complete enabled bus steps in this order before committing.
        Hw.Drive(Writeback, fill & dirty);
        Hw.Drive(Allocate, fill);
        Hw.Drive(WriteWord, store & (through | bypass));
        Hw.Drive(DirtyAfter, (dirty & ~fill)
            | (store & ~bypass & ~through));
    }
}
