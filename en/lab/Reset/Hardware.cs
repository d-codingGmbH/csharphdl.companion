#nullable disable
using CSharpHDL;

namespace Book.Lab;

[MemoryDepth(4)]
public readonly struct Depth : IMemoryDepth { }

[Module]
public sealed class QueueControl {
    public Input<Logic4> Clock, Clear, Reset, Run, Read, Store;
    public Input<Bits<DepthAddress<Depth>>> Index;
    public Input<Bits<W8>> Data;
    public Output<Bits<W8>> Result;
    public Output<Logic4> Active;
    [Initial("0")]
    [AsyncResetValue("0")]
    public Register<Logic4> Busy;
    public Register<Bits<W8>> Q;

    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(Read),
        nameof(Index), nameof(Q), WriteEnable = nameof(Store),
        WriteAddress = nameof(Index), WriteData = nameof(Data),
        Collision = MemoryCollisionMode.WriteFirst)]
    public Ram<W8, Depth> Bank;

    [Clocked(nameof(Clock), Domain = "control",
        AsynchronousReset = nameof(Clear))]
    public void Update() {
        Hw.Next(Busy, Hw.Read(Run));
    }

    [Combinational]
    public void Observe() {
        Hw.Drive(Active, Hw.Q(Busy));
        Hw.Drive(Result, Hw.Q(Q));
    }
}
