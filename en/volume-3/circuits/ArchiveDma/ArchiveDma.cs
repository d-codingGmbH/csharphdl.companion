using CSharpHDL;
using BookWidths;

namespace Book.EX222;

[Module]
public sealed class ArchiveDma {
    public Input<Logic4> Clock, Reset, StartValid, Full;
    public Input<Logic4> WriteReady, WriteError, Visible;
    public Input<Bits<W32>> SourceData;
    public Output<Logic4> StartReady, WriteValid, Release, Fault;
    public Output<Bits<W8>> WordIndex;
    public Output<Bits<W32>> WriteData;
    [Initial("0")]
    public Register<Logic4> Copying;
    [Initial("0")]
    public Register<Logic4> Pending;
    [Initial("0")]
    public Register<Logic4> Failed;
    [Initial("00000000")]
    public Register<Bits<W8>> Position;
    [Initial("000")]
    public Register<Bits<W3>> Delay;

    [Combinational]
    public void Observe() {
        var run = ~Hw.Read(Reset);
        var idle = ~Hw.Q(Copying) & ~Hw.Q(Pending);
        Hw.Drive(StartReady, run & idle & ~Hw.Read(Full));
        Hw.Drive(WriteValid, run & Hw.Q(Copying));
        Hw.Drive(WordIndex, Hw.Q(Position));
        Hw.Drive(WriteData, Hw.Read(SourceData));
        var elapsed = Hw.Equal(Hw.Q(Delay), Hw.U<W3>(7));
        Hw.Drive(Release, run & Hw.Q(Pending) & elapsed & Hw.Read(Visible));
        Hw.Drive(Fault, run & Hw.Q(Failed));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        var reset = Hw.Read(Reset);
        var start = Hw.Read(StartReady) & Hw.Read(StartValid);
        var ack = Hw.Read(WriteValid) & Hw.Read(WriteReady);
        var error = ack & Hw.Read(WriteError);
        var last = Hw.Equal(Hw.Q(Position), Hw.U<W8>(143));
        var finish = ack & last & ~error;
        var step = ack & ~last & ~error;
        var index = Hw.Q(Position);
        Hw.Next(Position, Hw.Mux(reset | start, Hw.U<W8>(0),
            Hw.Mux(step, index + Hw.U<W8>(1), index)));
        Hw.Next(Copying, ~reset & (start | (Hw.Q(Copying) & ~error & ~finish)));
        Hw.Next(Failed, ~reset & ~start & (Hw.Q(Failed) | error));
        Hw.Next(Pending, ~reset & (finish | (Hw.Q(Pending) & ~Hw.Read(Release))));

        var delay = Hw.Q(Delay);
        var count = Hw.Q(Pending) & ~Hw.Equal(delay, Hw.U<W3>(7));
        Hw.Next(Delay, Hw.Mux(reset | start, Hw.U<W3>(0),
            Hw.Mux(count, delay + Hw.U<W3>(1), delay)));
    }
}
