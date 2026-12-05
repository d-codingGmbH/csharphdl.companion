using CSharpHDL;
using BookWidths;

namespace Book.EX093;

[Module]
[ClockDomain("source", nameof(SourceClock), nameof(ResetRequest), nameof(SourceReset), 2,
    nameof(S0), nameof(S1))]
[ClockDomain("destination", nameof(DestinationClock), nameof(ResetRequest),
    nameof(DestinationReset), 2, nameof(D0), nameof(D1))]
public sealed class Hardware {
    public Input<Logic4> SourceClock, DestinationClock, ResetRequest;
    public Signal<Logic4> SourceReset, DestinationReset;
    [Initial("0")] public Register<Logic4> S0;
    [Initial("0")] public Register<Logic4> S1;
    [Initial("0")] public Register<Logic4> D0;
    [Initial("0")] public Register<Logic4> D1;
    public Input<Logic4> Offer;
    public Input<Bits<W8>> OfferedWord;
    [Initial("0")] public Register<Logic4> Request;
    [Initial("0")] public Register<Logic4> Ack;
    [Initial("0")] public Register<Logic4> R1;
    [Initial("0")] public Register<Logic4> R2;
    [Initial("0")] public Register<Logic4> A1;
    [Initial("0")] public Register<Logic4> A2;
    [Initial("1")] public Register<Logic4> Ready;
    [Initial("00000000")] public Register<Bits<W8>> Data;
    [Initial("00000000")] public Register<Bits<W8>> Captured;
    [Initial("0")] public Register<Logic4> CaptureValid;

    [Combinational]
    public void Observe() {
        Hw.Drive(SourceReset, Hw.Read(ResetRequest) | Hw.Q(S1));
        Hw.Drive(DestinationReset, Hw.Read(ResetRequest) | Hw.Q(D1));
    }

    [Clocked(nameof(SourceClock), Domain = "source")]
    public void SourceEdge() {
        Hw.Next(S0, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Logic4.Zero));
        Hw.Next(S1, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Hw.Q(S0)));
        var reset = Hw.Read(SourceReset);
        var take = Hw.Q(Ready) & Hw.Read(Offer);
        Hw.Next(A1, Hw.Mux(reset, Logic4.Zero, Hw.Q(Ack)));
        Hw.Next(A2, Hw.Mux(reset, Logic4.Zero, Hw.Q(A1)));
        Hw.Next(Request, Hw.Mux(reset, Logic4.Zero, Hw.Mux(take, Logic4.One,
            Hw.Mux(Hw.Q(Request) & Hw.Q(A2), Logic4.Zero, Hw.Q(Request)))));
        Hw.Next(Ready, Hw.Mux(reset, Logic4.One, Hw.Mux(take, Logic4.Zero,
            Hw.Mux(~Hw.Q(Request) & ~Hw.Q(A2), Logic4.One,
            Hw.Q(Ready)))));
        Hw.Next(Data, Hw.Mux(~reset & take, Hw.Read(OfferedWord),
            Hw.Q(Data)));
    }

    [Clocked(nameof(DestinationClock), Domain = "destination")]
    public void DestinationEdge() {
        Hw.Next(D0, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Logic4.Zero));
        Hw.Next(D1, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Hw.Q(D0)));
        var reset = Hw.Read(DestinationReset);
        var take = Hw.Q(R2) & ~Hw.Q(Ack);
        Hw.Next(R1, Hw.Mux(reset, Logic4.Zero, Hw.Q(Request)));
        Hw.Next(R2, Hw.Mux(reset, Logic4.Zero, Hw.Q(R1)));
        Hw.Next(Ack, Hw.Mux(reset, Logic4.Zero, Hw.Q(R2)));
        Hw.Next(Captured, Hw.Mux(~reset & take, Hw.Q(Data),
            Hw.Q(Captured)));
        Hw.Next(CaptureValid, ~reset & take);
    }
}
