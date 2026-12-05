#nullable disable
using CSharpHDL;

namespace Book.Lab;

[BitWidth(32)]
public readonly struct Word : IWidth { }

[MemoryDepth(4)]
public readonly struct Depth : IMemoryDepth { }

[Module]
public sealed class ByteStore {
    public Input<Logic4> Clock, Reset, Read, Store;
    public Input<Bits<DepthAddress<Depth>>> Index;
    public Input<Bits<Word>> Data;
    public Input<Bits<W4>> Mask;
    public Output<Bits<Word>> Result;
    public Register<Bits<Word>> Q;

    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(Read),
        nameof(Index), nameof(Q), WriteEnable = nameof(Store),
        WriteAddress = nameof(Index), WriteData = nameof(Data),
        ByteEnable = nameof(Mask),
        Collision = MemoryCollisionMode.WriteFirst)]
    public Ram<Word, Depth> Bank;

    [Combinational]
    public void Observe() {
        Hw.Drive(Result, Hw.Q(Q));
    }
}
