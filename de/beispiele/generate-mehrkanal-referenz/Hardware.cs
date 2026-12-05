using CSharpHDL;
using BookWidths;

namespace Book.EX112;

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
public class GroupWire {
    public const int Count = 2;
    public Input<Bits<W16>> Data;
    public Output<Bits<W16>> Output;
    [HardwareArray(Count)] public Input<Bits<W8>>[] Inputs;
    [HardwareArray(Count)] public Output<Bits<W8>>[] Outputs;
    public Input<Bits<W2>> Enable;
    [HardwareArray(Count)] public Output<Logic4>[] Enables;

    [Combinational]
    public void Evaluate() {
        // BEGIN FIXED WIRING
        var result = Hw.U<W16>(0);
        Hw.Drive(Outputs[0], Hw.To<W8>.Slice(Hw.Read(Data), 7, 0));
        result = result |
            Hw.ShiftLeft(Hw.To<W16>.ZeroExtend(Hw.Read(Inputs[0])), 0);
        Hw.Drive(Enables[0], ~Hw.Equal(Hw.Read(Enable) & Hw.U<W2>(1),
            Hw.U<W2>(0)));
        Hw.Drive(Outputs[1], Hw.To<W8>.Slice(Hw.Read(Data), 15, 8));
        result = result |
            Hw.ShiftLeft(Hw.To<W16>.ZeroExtend(Hw.Read(Inputs[1])), 8);
        Hw.Drive(Enables[1], ~Hw.Equal(Hw.Read(Enable) & Hw.U<W2>(2),
            Hw.U<W2>(0)));
        Hw.Drive(Output, result);
        // END FIXED WIRING
    }
}

[Module]
public class Group {
    public Input<Logic4> Clock, Reset;
    public Input<Bits<W2>> Enable;
    public Input<Bits<W16>> Data;
    public Output<Bits<W16>> Output;
    [Instance]
    [Connect("Data", nameof(Data))]
    [Connect("Enable", nameof(Enable))]
    [Connect("Output", nameof(Output))]
    public GroupWire Wire;
    [Instance]
    [Repeat(0, 2, 1, "lanes")]
    [Connect("Clock", nameof(Clock))]
    [Connect("Reset", nameof(Reset))]
    [Connect("Enable", "Wire.Enables[$index]")]
    [Connect("D", "Wire.Outputs[$index]")]
    [Connect("Q", "Wire.Inputs[$index]")]
    public Lane[] Units;
}

[Module]
public class TopWire {
    public const int Groups = 2;
    public Input<Bits<W4>> Enable;
    public Input<Bits<W32>> Data;
    public Output<Bits<W32>> Output;
    [HardwareArray(Groups)] public Output<Bits<W2>>[] Enables;
    [HardwareArray(Groups)] public Input<Bits<W16>>[] Inputs;
    [HardwareArray(Groups)] public Output<Bits<W16>>[] Outputs;

    [Combinational]
    public void Evaluate() {
        // BEGIN FIXED WIRING
        var result = Hw.U<W32>(0);
        Hw.Drive(Outputs[0], Hw.To<W16>.Slice(Hw.Read(Data), 15, 0));
        result = result |
            Hw.ShiftLeft(Hw.To<W32>.ZeroExtend(Hw.Read(Inputs[0])), 0);
        Hw.Drive(Enables[0], Hw.To<W2>.Slice(Hw.Read(Enable), 1, 0));
        Hw.Drive(Outputs[1], Hw.To<W16>.Slice(Hw.Read(Data), 31, 16));
        result = result |
            Hw.ShiftLeft(Hw.To<W32>.ZeroExtend(Hw.Read(Inputs[1])), 16);
        Hw.Drive(Enables[1], Hw.To<W2>.Slice(Hw.Read(Enable), 3, 2));
        Hw.Drive(Output, result);
        // END FIXED WIRING
    }
}

[Module]
public sealed class Hardware {
    public const int Groups = 2;
    public Input<Logic4> Clock, Reset;
    public Input<Bits<W4>> Enable;
    public Input<Bits<W32>> Data;
    public Output<Bits<W32>> Output;
    [Instance]
    [Connect("Data", nameof(Data))]
    [Connect("Enable", nameof(Enable))]
    [Connect("Output", nameof(Output))]
    public TopWire Wire;
    [Instance]
    [Repeat(0, Groups, 1, "groups")]
    [Connect("Clock", nameof(Clock))]
    [Connect("Reset", nameof(Reset))]
    [Connect("Enable", "Wire.Enables[$index]")]
    [Connect("Data", "Wire.Outputs[$index]")]
    [Connect("Output", "Wire.Inputs[$index]")]
    public Group[] Units;
}
