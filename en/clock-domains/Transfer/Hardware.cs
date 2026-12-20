#nullable disable
using CSharpHDL;

namespace Book.Lab;

[Module]
[ClockDomain("sample", nameof(Fast), nameof(Clear),
    nameof(ResetF), 2, nameof(F0), nameof(F1))]
[ClockDomain("report", nameof(Slow), nameof(Clear),
    nameof(ResetS), 2, nameof(S0), nameof(S1))]
public sealed class Transfer {
    public Input<Logic4> Fast, Slow, Clear, Offer, Finish;
    public Input<Bits<W4>> Block;
    public Output<Bits<W4>> Report;
    public Output<Logic4> Available, Pending;
    public Signal<Logic4> ResetF, ResetS;
    public Register<Logic4> F0, F1, S0, S1;
    public Register<Logic4> Request, R1, R2, Ack, A1, A2;
    public Register<Bits<W4>> Held, Delivered;

    [Combinational]
    public void Observe() {
        Hw.Drive(ResetF, Hw.Read(Clear) | Hw.Q(F1));
        Hw.Drive(ResetS, Hw.Read(Clear) | Hw.Q(S1));
        Hw.Drive(Available, ~(Hw.Q(Request) ^ Hw.Q(A2)));
        Hw.Drive(Pending, Hw.Q(R2) ^ Hw.Q(Ack));
        Hw.Drive(Report, Hw.Q(Delivered));
    }

    [Clocked(nameof(Fast), Domain = "sample")]
    public void Send() {
        Hw.Next(F0, Hw.Mux(Hw.Read(Clear), Logic4.One, Logic4.Zero));
        Hw.Next(F1, Hw.Mux(Hw.Read(Clear), Logic4.One, Hw.Q(F0)));
        var reset = Hw.Read(ResetF);
        var free = ~(Hw.Q(Request) ^ Hw.Q(A2));
        var send = Hw.Read(Offer) & free;
        Hw.Next(A1, Hw.Mux(reset, Logic4.Zero, Hw.Q(Ack)));
        Hw.Next(A2, Hw.Mux(reset, Logic4.Zero, Hw.Q(A1)));
        Hw.Next(Request, Hw.Mux(reset, Logic4.Zero, Hw.Q(Request) ^ send));
        var data = Hw.Mux(send, Hw.Read(Block), Hw.Q(Held));
        Hw.Next(Held, Hw.Mux(reset, Hw.U<W4>(0), data));
    }

    [Clocked(nameof(Slow), Domain = "report")]
    public void Receive() {
        Hw.Next(S0, Hw.Mux(Hw.Read(Clear), Logic4.One, Logic4.Zero));
        Hw.Next(S1, Hw.Mux(Hw.Read(Clear), Logic4.One, Hw.Q(S0)));
        var reset = Hw.Read(ResetS);
        var take = Hw.Read(Finish) & (Hw.Q(R2) ^ Hw.Q(Ack));
        Hw.Next(R1, Hw.Mux(reset, Logic4.Zero, Hw.Q(Request)));
        Hw.Next(R2, Hw.Mux(reset, Logic4.Zero, Hw.Q(R1)));
        Hw.Next(Ack, Hw.Mux(reset, Logic4.Zero, Hw.Q(Ack) ^ take));
        var data = Hw.Mux(take, Hw.Q(Held), Hw.Q(Delivered));
        Hw.Next(Delivered, Hw.Mux(reset, Hw.U<W4>(0), data));
    }
}
