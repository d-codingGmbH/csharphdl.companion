using CSharpHDL;
using BookWidths;

namespace Book.EX167;

[MemoryDepth(1024)]
public readonly struct TableDeepDepth : IMemoryDepth { }

[Module]
public sealed class TableDeep {
    public Input<Logic4> Clock, Reset, ReadEnable, WriteEnable;
    public Input<Bits<DepthAddress<TableDeepDepth>>> ReadAddress;
    public Input<Bits<DepthAddress<TableDeepDepth>>> WriteAddress;
    public Input<Bits<W8>> WriteData;
    public Output<Bits<W8>> Value;
    public Register<Bits<W8>> ReadQ;

    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(ReadEnable),
        nameof(ReadAddress), nameof(ReadQ),
        WriteEnable = nameof(WriteEnable),
        WriteAddress = nameof(WriteAddress),
        WriteData = nameof(WriteData),
        Collision = MemoryCollisionMode.ReadFirst)]
    public Ram<W8, TableDeepDepth> Memory;

    [Combinational]
    public void Observe() {
        Hw.Drive(Value, Hw.Q(ReadQ));
    }
}
