using CSharpHDL;
using BookWidths;

namespace Book.EX109;

[Module]
public class Lane {
    public Input<Logic4> Clock, Reset, Enable;
    public Input<Bits<W8>> D;
    public Output<Bits<W8>> Q;
    [Initial("00000000")] public Register<Bits<W8>> State;

    [Combinational] public void Observe() => Hw.Drive(Q, Hw.Q(State));

    [Clocked(nameof(Clock))]
    public void Tick() => Hw.Next(State, Hw.Mux(Hw.Read(Reset), Hw.U<W8>(0),
        Hw.Mux(Hw.Read(Enable), Hw.Read(D) ^ Hw.U<W8>(255), Hw.Q(State))));
}

[Module]
public class Wiring {
    public const int Count = 3;
    public Input<Bits<W32>> Data;
    public Output<Bits<W32>> Output;
    [HardwareArray(Count)] public Input<Bits<W8>>[] Inputs;
    [HardwareArray(Count)] public Output<Bits<W8>>[] Outputs;
    public Input<Bits<W4>> Enable;
    [HardwareArray(Count)] public Output<Logic4>[] Enables;

    [Combinational]
    public void Evaluate() {
        // BEGIN FIXED WIRING
        var result = Hw.U<W32>(0);
        Hw.Drive(Outputs[0], Hw.To<W8>.Slice(Hw.Read(Data), 7, 0));
        result = result |
            Hw.ShiftLeft(Hw.To<W32>.ZeroExtend(Hw.Read(Inputs[0])), 0);
        Hw.Drive(Enables[0], ~Hw.Equal(Hw.Read(Enable) & Hw.U<W4>(1),
            Hw.U<W4>(0)));
        Hw.Drive(Outputs[1], Hw.To<W8>.Slice(Hw.Read(Data), 15, 8));
        result = result |
            Hw.ShiftLeft(Hw.To<W32>.ZeroExtend(Hw.Read(Inputs[1])), 8);
        Hw.Drive(Enables[1], ~Hw.Equal(Hw.Read(Enable) & Hw.U<W4>(2),
            Hw.U<W4>(0)));
        Hw.Drive(Outputs[2], Hw.To<W8>.Slice(Hw.Read(Data), 23, 16));
        result = result |
            Hw.ShiftLeft(Hw.To<W32>.ZeroExtend(Hw.Read(Inputs[2])), 16);
        Hw.Drive(Enables[2], ~Hw.Equal(Hw.Read(Enable) & Hw.U<W4>(4),
            Hw.U<W4>(0)));
        Hw.Drive(Output, result);
        // END FIXED WIRING
    }
}

[Module]
public sealed class Hardware {
    public const int Count = 3;
    public Input<Logic4> Clock, Reset;
    public Input<Bits<W4>> Enable;
    public Input<Bits<W32>> Data;
    public Output<Bits<W32>> Output;
    [Instance]
    [Connect("Data", nameof(Data))]
    [Connect("Enable", nameof(Enable))]
    [Connect("Output", nameof(Output))]
    public Wiring Wire;
    [Instance]
    [Repeat(0, Count, 1, "lanes")]
    [Connect("Clock", nameof(Clock))]
    [Connect("Reset", nameof(Reset))]
    [Connect("Enable", "Wire.Enables[$index]")]
    [Connect("D", "Wire.Outputs[$index]")]
    [Connect("Q", "Wire.Inputs[$index]")]
    public Lane[] Units;
}
