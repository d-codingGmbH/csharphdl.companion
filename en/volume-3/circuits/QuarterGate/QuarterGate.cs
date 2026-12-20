using CSharpHDL;
using BookWidths;

namespace Book.EX178;

[Module]
public sealed class QuarterGate {
    public Input<Logic4> Clock, Reset, Sample;
    public Input<Bits<W2>> Channel;
    public Output<Bits<W2>> Phase;
    public Output<Logic4> Keep;

    [HardwareArray(4)]
    [Initial("00")]
    public Register<Bits<W2>>[] Count;

    [Combinational]
    public void Observe() {
        var phase = Hw.Q(Count[0]);
        for (int i = 1; i < 4; i += 1) {
            var match = Hw.Equal(Hw.Read(Channel), Hw.U<W2>((ulong)i));
            phase = Hw.Mux(match, Hw.Q(Count[i]), phase);
        }
        Hw.Drive(Phase, phase);
        Hw.Drive(Keep, Hw.Read(Sample) & ~Hw.Read(Reset)
            & Hw.Equal(phase, Hw.U<W2>(3)));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        for (int i = 0; i < 4; i += 1) {
            var match = Hw.Equal(Hw.Read(Channel), Hw.U<W2>((ulong)i));
            var take = Hw.And(Hw.Read(Sample), match);
            var old = Hw.Q(Count[i]);
            var step = Hw.Mux(take, Hw.Add(old, Hw.U<W2>(1)), old);
            Hw.Next(Count[i], Hw.Mux(Hw.Read(Reset), Hw.U<W2>(0), step));
        }
    }
}
