using CSharpHDL;
using BookWidths;

namespace Book.SampledControl;

[BitWidth(23)]
public readonly struct W23 : IWidth { }

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, Reset, Enable, Stall;
    public Input<SignedBits<W23>> Microvolts;
    public Output<Bits<W8>> Code;
    public Output<Logic4> Control;
    [Initial("00000000")] private Register<Bits<W8>> Sample;

    [Combinational]
    public void Observe() {
        Hw.Drive(Code, Hw.Q(Sample));
        Hw.Drive(Control, Hw.Equal(Hw.Q(Sample) & Hw.U<W8>(128), Hw.U<W8>(128)));
    }

    [Clocked(nameof(Clock))]
    public void Capture() {
        if (Hw.Is1(Hw.Read(Reset))) {
            Hw.Next(Sample, Hw.U<W8>(0));
        } else if (Hw.Is1(Hw.Read(Enable) & ~Hw.Read(Stall))) {
            Hw.Next(Sample, FixedPoint.ConvertUnsigned<W8, W23>(Hw.Read(Microvolts), 12,
                0, FixedPointRounding.TowardZero, FixedPointOverflow.Saturate));
        }
    }
}
