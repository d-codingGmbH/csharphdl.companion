using CSharpHDL;
namespace Reader;

[Module]
public class Fifo<W, D> where W : struct, IWidth where D : struct, IMemoryDepth {
    public Input<Logic4> Clock, Reset, Put, Take;
    public Input<Bits<W>> Data;
    public Output<Bits<W>> Result;
    public Output<Bits<DepthCount<D>>> Count;

    [InitialZero] public Register<Bits<DepthCount<D>>> level;
    [InitialZero] public Register<Bits<DepthAddress<D>>> head, tail;
    public Register<Bits<W>> word;
    public Signal<Bits<W>> stored;
    public Signal<Logic4> dequeue, enqueue;
    public Signal<Bits<DepthAddress<D>>> readAt, writeAt;

    [MemoryPorts(nameof(Clock), nameof(Reset), nameof(dequeue), nameof(readAt),
        nameof(word), WriteEnable = nameof(enqueue), WriteAddress = nameof(writeAt),
        WriteData = nameof(stored), Collision = MemoryCollisionMode.ReadFirst)]
    public Ram<W, D> bank;

    [Combinational]
    public void Ports() {
        Hw.Drive(dequeue, ~Hw.Read(Reset) & (Hw.Read(Take) &
            ~Hw.Equal(Hw.Q(level), Hw.U<DepthCount<D>>(0))));
        Hw.Drive(enqueue, ~Hw.Read(Reset) & (Hw.Read(Put) &
            (Hw.Read(dequeue) | ~Hw.Equal(Hw.Q(level),
            Hw.MemoryCapacity<D>()))));
        Hw.Drive(readAt, Hw.Q(head));
        Hw.Drive(writeAt, Hw.Q(tail));
        Hw.Drive(stored, Hw.Read(Data));
        Hw.Drive(Result, Hw.Q(word));
        Hw.Drive(Count, Hw.Q(level));
    }

    [Clocked(nameof(Clock))]
    public void Advance() {
        var zero = Hw.U<DepthAddress<D>>(0);
        var one = Hw.U<DepthAddress<D>>(1);
        Hw.Next(head, Hw.Mux(Hw.Read(Reset), zero, Hw.Mux(Hw.Read(dequeue),
            Hw.Mux(Hw.Equal(Hw.Q(head), Hw.MemoryLastAddress<D>()), zero,
            Hw.Q(head) + one), Hw.Q(head))));
        Hw.Next(tail, Hw.Mux(Hw.Read(Reset), zero, Hw.Mux(Hw.Read(enqueue),
            Hw.Mux(Hw.Equal(Hw.Q(tail), Hw.MemoryLastAddress<D>()), zero,
            Hw.Q(tail) + one), Hw.Q(tail))));
        var inc = Hw.U<DepthCount<D>>(1);
        Hw.Next(level, Hw.Mux(Hw.Read(Reset), Hw.U<DepthCount<D>>(0),
            Hw.Mux(Hw.Read(enqueue) ^ Hw.Read(dequeue), Hw.Mux(Hw.Read(enqueue),
            Hw.Q(level) + inc,
            Hw.Q(level) - inc), Hw.Q(level))));
    }
}
