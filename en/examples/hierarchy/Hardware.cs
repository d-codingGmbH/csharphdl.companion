using CSharpHDL;
using BookWidths;

namespace Book.EX039;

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
public class BankWire {
    public Input<Bits<W12>> D;
    public Output<Bits<W12>> Q;
    [HardwareArray(3)] public Input<Bits<W4>>[] Inputs;
    [HardwareArray(3)] public Output<Bits<W4>>[] Outputs;

    [Combinational]
    public void Evaluate() {
        var result = Hw.U<W12>(0);
        Hw.Drive(Outputs[0], Hw.To<W4>.Slice(Hw.Read(D), 3, 0));
        result = result |
            Hw.ShiftLeft(Hw.To<W12>.ZeroExtend(Hw.Read(Inputs[0])), 0);
        Hw.Drive(Outputs[1], Hw.To<W4>.Slice(Hw.Read(D), 7, 4));
        result = result |
            Hw.ShiftLeft(Hw.To<W12>.ZeroExtend(Hw.Read(Inputs[1])), 4);
        Hw.Drive(Outputs[2], Hw.To<W4>.Slice(Hw.Read(D), 11, 8));
        result = result |
            Hw.ShiftLeft(Hw.To<W12>.ZeroExtend(Hw.Read(Inputs[2])), 8);
        Hw.Drive(Q, result);
    }
}

[Module]
public class Bank {
    public Input<Logic4> Enable;
    public Input<Bits<W12>> D;
    public Output<Bits<W12>> Q;
    [Instance]
    [Connect("D", nameof(D))]
    [Connect("Q", nameof(Q))]
    public BankWire Wire;
    [Instance]
    [Repeat(0, 3, 1, "units")]
    [Connect("Enable", nameof(Enable))]
    [Connect("D", "Wire.Outputs[$index]")]
    [Connect("Q", "Wire.Inputs[$index]")]
    public Lane[] Units;
}

[Module]
public class TopWire {
    public Input<Bits<W24>> D;
    public Output<Bits<W24>> Q;
    [HardwareArray(2)] public Input<Bits<W12>>[] Inputs;
    [HardwareArray(2)] public Output<Bits<W12>>[] Outputs;

    [Combinational]
    public void Evaluate() {
        var result = Hw.U<W24>(0);
        Hw.Drive(Outputs[0], Hw.To<W12>.Slice(Hw.Read(D), 11, 0));
        result = result |
            Hw.ShiftLeft(Hw.To<W24>.ZeroExtend(Hw.Read(Inputs[0])), 0);
        Hw.Drive(Outputs[1], Hw.To<W12>.Slice(Hw.Read(D), 23, 12));
        result = result |
            Hw.ShiftLeft(Hw.To<W24>.ZeroExtend(Hw.Read(Inputs[1])), 12);
        Hw.Drive(Q, result);
    }
}

[Module]
public class Hardware {
    public Input<Logic4> Enable;
    public Input<Bits<W24>> D;
    public Output<Bits<W24>> Q;
    [Instance]
    [Connect("D", nameof(D))]
    [Connect("Q", nameof(Q))]
    public TopWire Wire;
    [Instance]
    [Repeat(0, 2, 1, "units")]
    [Connect("Enable", nameof(Enable))]
    [Connect("D", "Wire.Outputs[$index]")]
    [Connect("Q", "Wire.Inputs[$index]")]
    public Bank[] Units;
}
