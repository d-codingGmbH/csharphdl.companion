#nullable disable
using CSharpHDL;

namespace Book.Lab;

[BitWidth(32)]
public readonly struct Word : IWidth { }

[MemoryDepth(32)]
public readonly struct Locations : IMemoryDepth { }

[Module]
public sealed class Sources {
    public Input<Logic4> Clock, Reset, EnableA, EnableB, Store;
    public Input<Bits<DepthAddress<Locations>>> SelectA, SelectB, Target;
    public Input<Bits<Word>> InputWord;
    public Output<Bits<Word>> Left, Right;
    public Register<Bits<Word>> A, B;

    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(EnableA),
        nameof(SelectA), nameof(A), ReadEnableB = nameof(EnableB),
        ReadAddressB = nameof(SelectB), ReadQB = nameof(B),
        WriteEnable = nameof(Store), WriteAddress = nameof(Target),
        WriteData = nameof(InputWord),
        Collision = MemoryCollisionMode.ReadFirst)]
    public Ram<Word, Locations> File;

    [Combinational]
    public void ReadOperands() {
        Hw.Drive(Left, Hw.Q(A));
        Hw.Drive(Right, Hw.Q(B));
    }
}
