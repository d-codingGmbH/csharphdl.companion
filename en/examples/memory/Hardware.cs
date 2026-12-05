using CSharpHDL;
using BookWidths;

namespace Book.EX028;

[MemoryDepth(4)] public readonly struct Depth4 : IMemoryDepth { }

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, ReadEnable, WriteEnable;
    public Input<Bits<DepthAddress<Depth4>>> ReadAddress, WriteAddress;
    public Input<Bits<W8>> WriteData;
    public Signal<Logic4> Reset;
    public Register<Bits<W8>> ReadQ;
    public Register<Bits<W8>> RomQ;
    [MemoryImage("00010010", "00110100", "01010110", "01111000")]
    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(ReadEnable), nameof(ReadAddress),
        nameof(ReadQ), WriteEnable = nameof(WriteEnable),
        WriteAddress = nameof(WriteAddress), WriteData = nameof(WriteData),
        Collision = MemoryCollisionMode.ReadFirst)]
    public Ram<W8, Depth4> Memory;
    [MemoryImage("11000011", "01011010", "00000000", "11111111")]
    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(ReadEnable), nameof(ReadAddress),
        nameof(RomQ))]
    public Rom<W8, Depth4> Lookup;

    [Combinational] public void TieOffReset() => Hw.Drive(Reset, Logic4.Zero);
}
