using CSharpHDL;
using BookWidths;

namespace Book.EX167;

[MemoryDepth(8)]
public readonly struct TableEightDepth : IMemoryDepth { }

[Module]
public sealed class TableEight {
    public Input<Logic4> Clock, Reset, ReadEnable, WriteEnable;
    public Input<Bits<DepthAddress<TableEightDepth>>> ReadAddress;
    public Input<Bits<DepthAddress<TableEightDepth>>> WriteAddress;
    public Input<Bits<W8>> WriteData;
    public Output<Bits<W8>> Value;
    public Register<Bits<W8>> ReadQ;

    [MemoryImage("00000000", "00000000", "00000000", "00000000",
        "00000000", "00000000", "00000000", "00000000")]
    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(ReadEnable),
        nameof(ReadAddress), nameof(ReadQ),
        WriteEnable = nameof(WriteEnable),
        WriteAddress = nameof(WriteAddress),
        WriteData = nameof(WriteData),
        Collision = MemoryCollisionMode.ReadFirst)]
    public Ram<W8, TableEightDepth> Memory;

    [Combinational]
    public void Observe() {
        Hw.Drive(Value, Hw.Q(ReadQ));
    }
}
