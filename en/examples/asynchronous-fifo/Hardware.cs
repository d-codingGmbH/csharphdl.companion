using CSharpHDL;
using BookWidths;

namespace Book.EX095;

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
    public Input<Logic4> Offer, Want;
    public Input<Bits<W8>> OfferedWord;
    public Output<Logic4> Full, Empty;
    [Initial("000")] public Register<Bits<W3>> W;
    [Initial("000")] public Register<Bits<W3>> R;
    [Initial("000")] public Register<Bits<W3>> ReadSync1;
    [Initial("000")] public Register<Bits<W3>> ReadSync2;
    [Initial("000")] public Register<Bits<W3>> WriteSync1;
    [Initial("000")] public Register<Bits<W3>> WriteSync2;
    [HardwareArray(4)]
    [Initial("00000000")]
    public Register<Bits<W8>>[] Words;
    [Initial("00000000")] public Register<Bits<W8>> ReadData;
    [Initial("0")] public Register<Logic4> WriteAccepted;
    [Initial("0")] public Register<Logic4> ReadAccepted;

    [Combinational]
    public void Observe() {
        Hw.Drive(SourceReset, Hw.Read(ResetRequest) | Hw.Q(S1));
        Hw.Drive(DestinationReset, Hw.Read(ResetRequest) | Hw.Q(D1));
        var seenR = Hw.Q(ReadSync2) ^ (Hw.LogicalShiftRight(Hw.Q(ReadSync2),
            1) ^ Hw.LogicalShiftRight(Hw.Q(ReadSync2), 2));
        var distance = Hw.Q(W) + ~seenR + Hw.U<W3>(1);
        var seenW = Hw.Q(WriteSync2) ^ (Hw.LogicalShiftRight(Hw.Q(WriteSync2),
            1) ^ Hw.LogicalShiftRight(Hw.Q(WriteSync2), 2));
        Hw.Drive(Full, Hw.Equal(distance, Hw.U<W3>(4)));
        Hw.Drive(Empty, Hw.Equal(Hw.Q(R), seenW));
    }

    [Clocked(nameof(SourceClock), Domain = "source")]
    public void WriterEdge() {
        Hw.Next(S0, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Logic4.Zero));
        Hw.Next(S1, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Hw.Q(S0)));
        var reset = Hw.Read(SourceReset);
        var take = ~reset & (Hw.Read(Offer) & ~Hw.Read(Full));
        Hw.Next(ReadSync1, Hw.Mux(reset, Hw.U<W3>(0), Hw.Q(R) ^
            Hw.LogicalShiftRight(Hw.Q(R), 1)));
        Hw.Next(ReadSync2, Hw.Mux(reset, Hw.U<W3>(0), Hw.Q(ReadSync1)));
        Hw.Next(W, Hw.Mux(reset, Hw.U<W3>(0), Hw.Mux(take, Hw.Q(W) +
            Hw.U<W3>(1), Hw.Q(W))));
        Hw.Next(WriteAccepted, take);
        for (int i = 0; i < 4; i += 1)
            Hw.Next(Words[i], Hw.Mux(Hw.And(take, Hw.Equal(Hw.To<W2>.Truncate(Hw.Q(W)),
                Hw.U<W2>((ulong)i))), Hw.Read(OfferedWord), Hw.Q(Words[i])));
    }

    [Clocked(nameof(DestinationClock), Domain = "destination")]
    public void ReaderEdge() {
        Hw.Next(D0, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Logic4.Zero));
        Hw.Next(D1, Hw.Mux(Hw.Read(ResetRequest), Logic4.One, Hw.Q(D0)));
        var reset = Hw.Read(DestinationReset);
        var take = ~reset & (Hw.Read(Want) & ~Hw.Read(Empty));
        Hw.Next(WriteSync1, Hw.Mux(reset, Hw.U<W3>(0), Hw.Q(W) ^
            Hw.LogicalShiftRight(Hw.Q(W), 1)));
        Hw.Next(WriteSync2, Hw.Mux(reset, Hw.U<W3>(0), Hw.Q(WriteSync1)));
        Hw.Next(R, Hw.Mux(reset, Hw.U<W3>(0), Hw.Mux(take, Hw.Q(R) +
            Hw.U<W3>(1), Hw.Q(R))));
        Hw.Next(ReadAccepted, take);
        var value = Hw.Q(ReadData);
        for (int i = 0; i < 4; i += 1)
            value = Hw.Mux(Hw.Equal(Hw.To<W2>.Truncate(Hw.Q(R)), Hw.U<W2>((ulong)i)),
                Hw.Q(Words[i]), value);
        Hw.Next(ReadData, Hw.Mux(take, value, Hw.Q(ReadData)));
    }
}
