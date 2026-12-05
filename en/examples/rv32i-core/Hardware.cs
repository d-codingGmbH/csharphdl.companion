using CSharpHDL;
using BookWidths;

namespace Book.LP02;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock;
    public Input<Logic4> Reset;
    public Input<Logic4> FetchReady;
    public Input<Logic4> FetchError;
    public Input<Bits<W32>> FetchData;
    public Input<Logic4> MemoryReady;
    public Input<Logic4> MemoryError;
    public Input<Bits<W32>> MemoryReadData;
    public Input<Logic4> DeviceReady;
    public Input<Logic4> DeviceError;
    public Input<Logic4> Event;
    public Output<Logic4> FetchValid;
    public Output<Bits<W32>> FetchAddress;
    public Output<Bits<W32>> PC;
    public Output<Bits<W3>> Phase;
    public Output<Logic4> TrapValid;
    public Output<Bits<W4>> TrapCause;
    public Output<Bits<W32>> TrapPC;
    public Output<Bits<W32>> TrapAddress;
    public Output<Logic4> TrapHasAddress;
    public Output<Logic4> Retired;
    public Output<Bits<W32>> RetirePC;
    public Output<Bits<W32>> RetireInstruction;
    public Output<Bits<W32>> RetireNextPC;
    public Output<Logic4> RetireWrite;
    public Output<Bits<W5>> RetireDestination;
    public Output<Bits<W32>> RetireData;
    public Output<Logic4> RetireFence;
    public Output<Logic4> MemoryValid;
    public Output<Logic4> MemoryWrite;
    public Output<Bits<W32>> MemoryAddress;
    public Output<Bits<W4>> MemoryMask;
    public Output<Bits<W32>> MemoryWriteData;
    public Output<Logic4> BusValid;
    public Output<Logic4> BusWrite;
    public Output<Bits<W32>> BusAddress;
    public Output<Bits<W4>> BusMask;
    public Output<Bits<W32>> BusWriteData;
    public Output<Logic4> BusReady;
    public Output<Logic4> BusError;
    public Output<Bits<W32>> BusReadData;
    public Output<Logic4> BusAccepted;
    public Output<Logic4> StationPending;
    public Output<Bits<W8>> StationData;
    public Output<Logic4> Sticky;
    public Output<Logic4> ArmedState;
    public Output<Logic4> InputAccepted;
    public Output<Logic4> OutputAccepted;
    [Instance]
    [Connect("Clock", "Clock")]
    [Connect("Reset", "Reset")]
    [Connect("FetchReady", "FetchReady")]
    [Connect("FetchError", "FetchError")]
    [Connect("FetchData", "FetchData")]
    [Connect("DataReady", "Bus.Ready")]
    [Connect("DataError", "Bus.Error")]
    [Connect("DataReadData", "Bus.ReadData")]
    [Connect("FetchValid", "FetchValid")]
    [Connect("FetchAddress", "FetchAddress")]
    [Connect("DataValid", "BusValid")]
    [Connect("DataWrite", "BusWrite")]
    [Connect("DataAddress", "BusAddress")]
    [Connect("DataMask", "BusMask")]
    [Connect("DataWriteData", "BusWriteData")]
    [Connect("PC", "PC")]
    [Connect("Phase", "Phase")]
    [Connect("TrapValid", "TrapValid")]
    [Connect("TrapCause", "TrapCause")]
    [Connect("TrapPC", "TrapPC")]
    [Connect("TrapAddress", "TrapAddress")]
    [Connect("TrapHasAddress", "TrapHasAddress")]
    [Connect("Retired", "Retired")]
    [Connect("RetirePC", "RetirePC")]
    [Connect("RetireInstruction", "RetireInstruction")]
    [Connect("RetireNextPC", "RetireNextPC")]
    [Connect("RetireWrite", "RetireWrite")]
    [Connect("RetireDestination", "RetireDestination")]
    [Connect("RetireData", "RetireData")]
    [Connect("RetireFence", "RetireFence")]
    public Core Cpu;
    [Instance]
    [Connect("Clock", "Clock")]
    [Connect("Reset", "Reset")]
    [Connect("MemoryReady", "MemoryReady")]
    [Connect("MemoryError", "MemoryError")]
    [Connect("MemoryReadData", "MemoryReadData")]
    [Connect("DeviceReady", "DeviceReady")]
    [Connect("DeviceError", "DeviceError")]
    [Connect("Event", "Event")]
    [Connect("Valid", "Cpu.DataValid")]
    [Connect("Write", "Cpu.DataWrite")]
    [Connect("Address", "Cpu.DataAddress")]
    [Connect("Mask", "Cpu.DataMask")]
    [Connect("WriteData", "Cpu.DataWriteData")]
    [Connect("MemoryValid", "MemoryValid")]
    [Connect("MemoryWrite", "MemoryWrite")]
    [Connect("MemoryAddress", "MemoryAddress")]
    [Connect("MemoryMask", "MemoryMask")]
    [Connect("MemoryWriteData", "MemoryWriteData")]
    [Connect("StationPending", "StationPending")]
    [Connect("StationData", "StationData")]
    [Connect("Sticky", "Sticky")]
    [Connect("ArmedState", "ArmedState")]
    [Connect("InputAccepted", "InputAccepted")]
    [Connect("OutputAccepted", "OutputAccepted")]
    [Connect("Ready", "BusReady")]
    [Connect("Error", "BusError")]
    [Connect("ReadData", "BusReadData")]
    [Connect("Accepted", "BusAccepted")]
    public SystemBus Bus;
}
