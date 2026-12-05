using CSharpHDL;
using BookWidths;

namespace Book.EX003;

[Module]
public class Lane {
    public Input<Logic4> Enable;
    public Input<Bits<W4>> D;
    public Output<Bits<W4>> Q;

    [Combinational]
    public void Evaluate() => Hw.Drive(Q, Hw.Mux(Hw.Read(Enable), Hw.Read(D),
        Hw.U<W4>(0)));
}

[Module]
public class Wiring {
    public const int Count = 3;
    public Input<Bits<W12>> Data;
    public Output<Bits<W12>> Output;
    [HardwareArray(Count)] public Input<Bits<W4>>[] Inputs;
    [HardwareArray(Count)] public Output<Bits<W4>>[] Outputs;

    [Combinational]
    public void Evaluate() {
        // BEGIN FIXED WIRING
        var result = Hw.U<W12>(0);
        Hw.Drive(Outputs[0], Hw.To<W4>.Slice(Hw.Read(Data), 3, 0));
        result = result |
            Hw.ShiftLeft(Hw.To<W12>.ZeroExtend(Hw.Read(Inputs[0])), 0);
        Hw.Drive(Outputs[1], Hw.To<W4>.Slice(Hw.Read(Data), 7, 4));
        result = result |
            Hw.ShiftLeft(Hw.To<W12>.ZeroExtend(Hw.Read(Inputs[1])), 4);
        Hw.Drive(Outputs[2], Hw.To<W4>.Slice(Hw.Read(Data), 11, 8));
        result = result |
            Hw.ShiftLeft(Hw.To<W12>.ZeroExtend(Hw.Read(Inputs[2])), 8);
        Hw.Drive(Output, result);
        // END FIXED WIRING
    }
}

[Module]
public sealed class Hardware {
    public Input<Logic4> Enable;
    public Input<Bits<W12>> D;
    public Output<Bits<W12>> Q;
    [Instance]
    [Connect("Data", nameof(D))]
    [Connect("Output", nameof(Q))]
    public Wiring Wire;
    [Instance]
    [Repeat(0, 3, 1, "lanes")]
    [Connect("Enable", nameof(Enable))]
    [Connect("D", "Wire.Outputs[$index]")]
    [Connect("Q", "Wire.Inputs[$index]")]
    public Lane[] Units;
}
