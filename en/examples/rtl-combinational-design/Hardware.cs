using CSharpHDL;
using BookWidths;

namespace Book.EX045;

[Module]
public sealed class Hardware {
    public Input<Logic4> Enable;
    public Input<Bits<W3>> Address;
    public Input<Bits<W4>> Request;
    public Output<Bits<W5>> Select;
    public Output<Bits<W4>> Grant;
    public Output<Bits<W2>> Index;
    public Output<Logic4> Invalid, Valid;

    [Combinational]
    public void Evaluate() {
        var select = Hw.U<W5>(0);
        for (int i = 0; i < 5; i += 1)
            select = Hw.Mux(Hw.Equal(Hw.Read(Address), Hw.U<W3>((ulong)i)),
                Hw.ShiftLeft(Hw.U<W5>(1), i), select);
        Hw.Drive(Select, Hw.Mux(Hw.Read(Enable), select, Hw.U<W5>(0)));
        Hw.Drive(Invalid, Hw.Read(Enable) & Hw.Equal(select, Hw.U<W5>(0)));
        var grant = Hw.U<W4>(0);
        var index = Hw.U<W2>(0);
        for (int i = 0; i < 4; i += 1) {
            var hit = Hw.Equal(Hw.And(Hw.Read(Request), Hw.ShiftLeft(Hw.U<W4>(1), i)),
                Hw.ShiftLeft(Hw.U<W4>(1), i));
            grant = Hw.Mux(hit, Hw.ShiftLeft(Hw.U<W4>(1), i), grant);
            index = Hw.Mux(hit, Hw.U<W2>((ulong)i), index);
        }
        Hw.Drive(Grant, grant);
        Hw.Drive(Index, index);
        Hw.Drive(Valid, ~Hw.Equal(grant, Hw.U<W4>(0)));
    }
}
