using CSharpHDL;
using BookWidths;

namespace Book.LP02;

// MMIO-1 interconnect. External memory responds on the same shared clock.
// An accepted error has no request-induced memory or peripheral side effect.
[Module]
public sealed class SystemBus {
    public Input<Logic4> Clock, Reset, Valid, Write;
    public Input<Bits<W32>> Address, WriteData;
    public Input<Bits<W4>> Mask;
    public Input<Logic4> MemoryReady, MemoryError, DeviceReady, DeviceError, Event;
    public Input<Bits<W32>> MemoryReadData;
    public Output<Logic4> Ready, Error, Accepted, MemoryValid, MemoryWrite;
    public Output<Bits<W32>> ReadData, MemoryAddress, MemoryWriteData;
    public Output<Bits<W4>> MemoryMask;
    public Output<Logic4> StationPending, Sticky, ArmedState, InputAccepted,
        OutputAccepted;
    public Output<Bits<W8>> StationData;
    [Initial("0")] public Register<Logic4> Armed;
    [Initial("0")] public Register<Logic4> Pending;
    [Initial("00000000")] public Register<Bits<W8>> Data;
    [Initial("0")] public Register<Logic4> EventBit;
    public Signal<Logic4> Gate, Rom, Ram, Device, BadRequest;
    public Signal<Logic4> StatusRequest, InputRequest, OutputRequest, EventsRequest;
    public Signal<Logic4> TakeInput, TakeOutput, ClearEvent;

    [Combinational]
    public void Decode() {
        var address = Hw.Read(Address);
        var mask = Hw.Read(Mask);
        var write = Hw.Read(Write);
        var aligned = Hw.Equal(address & Hw.U<W32>(3), Hw.U<W32>(0));
        var rom = Hw.Equal(Hw.To<W16>.Slice(address, 31, 16), Hw.U<W16>(0));
        var ram = Hw.Equal(Hw.To<W16>.Slice(address, 31, 16), Hw.U<W16>(4096));
        var device = Hw.Equal(address & Hw.U<W32>(0xfffffff0),
            Hw.U<W32>(0x20000000));
        var one = Hw.Equal(mask, Hw.U<W4>(1)) | (Hw.Equal(mask, Hw.U<W4>(2)) |
            (Hw.Equal(mask, Hw.U<W4>(4)) | Hw.Equal(mask, Hw.U<W4>(8))));
        var half = Hw.Equal(mask, Hw.U<W4>(3)) | Hw.Equal(mask, Hw.U<W4>(12));
        var word = Hw.Equal(mask, Hw.U<W4>(15));
        var byteOrWord = Hw.Equal(mask, Hw.U<W4>(1)) | word;
        var status = Hw.Equal(address, Hw.U<W32>(0x20000000));
        var input = Hw.Equal(address, Hw.U<W32>(0x20000004));
        var output = Hw.Equal(address, Hw.U<W32>(0x20000008));
        var events = Hw.Equal(address, Hw.U<W32>(0x2000000c));
        Hw.Drive(Rom, rom);
        Hw.Drive(Ram, ram);
        Hw.Drive(Device, device);
        Hw.Drive(StatusRequest, status & (~write & word));
        Hw.Drive(InputRequest, input & (write & byteOrWord));
        Hw.Drive(OutputRequest, output & (~write & byteOrWord));
        Hw.Drive(EventsRequest, events & (word | (one | half)));
        var permittedDevice = Hw.Read(StatusRequest) |
            (Hw.Read(InputRequest) | (Hw.Read(OutputRequest) |
            Hw.Read(EventsRequest)));
        var permittedMemory = (ram | rom & ~write) &
            (word | (one | half));
        Hw.Drive(BadRequest, ~(aligned & (permittedMemory |
            device & permittedDevice)));
        Hw.Drive(Gate, ~Hw.Read(Reset) & (Hw.Q(Armed) &
            Hw.Read(Valid)));
    }

    [Combinational]
    public void Respond() {
        var bad = Hw.Read(BadRequest);
        var memory = Hw.Read(Rom) | Hw.Read(Ram);
        var available = Hw.Read(StatusRequest) | (Hw.Read(EventsRequest) |
            (Hw.Read(InputRequest) & ~Hw.Q(Pending) |
            Hw.Read(OutputRequest) & Hw.Q(Pending)));
        var targetError = Hw.Mux(Hw.Read(Device), Hw.Read(DeviceError),
            Hw.Read(MemoryError));
        var deviceReady = Hw.Read(DeviceReady) & (bad |
            (targetError | available));
        var ready = Hw.Mux(Hw.Read(Device), deviceReady, Hw.Mux(bad, Logic4.One,
            Hw.Read(MemoryReady)));
        Hw.Drive(Ready, Hw.Read(Gate) & ready);
        Hw.Drive(Error, Hw.Read(Gate) & (bad | targetError));
        Hw.Drive(Accepted, Hw.Read(Valid) & Hw.Read(Ready));
        Hw.Drive(MemoryValid, Hw.Read(Gate) & (memory & ~bad));
        Hw.Drive(MemoryAddress, Hw.Read(Address));
        Hw.Drive(MemoryWrite, Hw.Read(Write));
        Hw.Drive(MemoryMask, Hw.Read(Mask));
        Hw.Drive(MemoryWriteData, Hw.Read(WriteData));
        var data = Hw.U<W32>(0);
        data = Hw.Mux(Hw.Read(StatusRequest), Hw.Mux(Hw.Q(Pending), Hw.U<W32>(2),
            Hw.U<W32>(1)), data);
        data = Hw.Mux(Hw.Read(OutputRequest), Hw.To<W32>.ZeroExtend(Hw.Q(Data)), data);
        var laneZero = ~Hw.Equal(Hw.Read(Mask) & Hw.U<W4>(1), Hw.U<W4>(0));
        data = Hw.Mux(Hw.Read(EventsRequest), Hw.Mux(laneZero & Hw.Q(EventBit),
            Hw.U<W32>(1), Hw.U<W32>(0)), data);
        data = Hw.Mux(memory, Hw.Read(MemoryReadData), data);
        Hw.Drive(ReadData, data);
        var successful = Hw.Read(Accepted) & ~Hw.Read(Error);
        Hw.Drive(TakeInput, successful & Hw.Read(InputRequest));
        Hw.Drive(TakeOutput, successful & Hw.Read(OutputRequest));
        Hw.Drive(ClearEvent, successful & (Hw.Read(EventsRequest) &
            (Hw.Read(Write) &
            (laneZero & ~Hw.Equal(Hw.Read(WriteData) & Hw.U<W32>(1),
            Hw.U<W32>(0))))));
        Hw.Drive(InputAccepted, Hw.Read(TakeInput));
        Hw.Drive(OutputAccepted, Hw.Read(TakeOutput));
        Hw.Drive(StationPending, Hw.Q(Pending));
        Hw.Drive(StationData, Hw.Q(Data));
        Hw.Drive(Sticky, Hw.Q(EventBit));
        Hw.Drive(ArmedState, Hw.Q(Armed));
    }

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Armed, Hw.Mux(Hw.Read(Reset), Logic4.Zero, Hw.Mux(Hw.Read(Accepted),
            Logic4.Zero, Hw.Mux(~Hw.Read(Valid), Logic4.One, Hw.Q(Armed)))));
        Hw.Next(Pending, Hw.Mux(Hw.Read(Reset), Logic4.Zero,
            Hw.Mux(Hw.Read(TakeInput), Logic4.One, Hw.Mux(Hw.Read(TakeOutput),
            Logic4.Zero, Hw.Q(Pending)))));
        Hw.Next(Data,
            Hw.Mux(Hw.Read(TakeInput), Hw.To<W8>.Truncate(Hw.Read(WriteData)) ^
            Hw.U<W8>(255), Hw.Q(Data)));
        Hw.Next(EventBit, Hw.Mux(Hw.Read(Reset), Logic4.Zero,
            Hw.Read(Event) | Hw.Q(EventBit) & ~Hw.Read(ClearEvent)));
    }
}
