using CSharpHDL;
using BookWidths;

namespace Book.LP02;

[Module]
public sealed class Core {
    public Input<Logic4> Clock;
    public Input<Logic4> Reset;
    public Input<Logic4> FetchReady;
    public Input<Logic4> FetchError;
    public Input<Bits<W32>> FetchData;
    public Input<Logic4> DataReady;
    public Input<Logic4> DataError;
    public Input<Bits<W32>> DataReadData;
    public Output<Logic4> FetchValid;
    public Output<Bits<W32>> FetchAddress;
    public Output<Logic4> DataValid;
    public Output<Logic4> DataWrite;
    public Output<Bits<W32>> DataAddress;
    public Output<Bits<W4>> DataMask;
    public Output<Bits<W32>> DataWriteData;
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
    [Instance]
    [Connect("Clock", "Clock")]
    [Connect("Reset", "Reset")]
    [Connect("FetchReady", "FetchReady")]
    [Connect("FetchError", "FetchError")]
    [Connect("FetchData", "FetchData")]
    [Connect("DataReady", "DataReady")]
    [Connect("DataError", "DataError")]
    [Connect("LoadedData", "Memory.Loaded")]
    [Connect("ExecuteValue", "Execute.Result")]
    [Connect("ExecuteNextPC", "Execute.NextPC")]
    [Connect("ExecuteFaultAddress", "Execute.FaultAddress")]
    [Connect("ExecuteCause", "Execute.Cause")]
    [Connect("ExecuteHasFaultAddress", "Execute.HasFaultAddress")]
    [Connect("EffectiveAddress", "Memory.Address")]
    [Connect("Destination", "Decoder.Destination")]
    [Connect("Operation", "Decoder.Operation")]
    [Connect("IsMemory", "Control.IsMemory")]
    [Connect("IsLoad", "Control.IsLoad")]
    [Connect("WritesRegister", "Control.WritesRegister")]
    [Connect("PC", "PC")]
    [Connect("FetchAddress", "FetchAddress")]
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
    [Connect("FetchValid", "FetchValid")]
    [Connect("DataValid", "DataValid")]
    public Controller Sequencer;
    [Instance]
    [Connect("Instruction", "Sequencer.Instruction")]
    public global::Book.EX118.Hardware Decoder;
    [Instance]
    [Connect("Clock", "Clock")]
    [Connect("Reset", "Reset")]
    [Connect("ReadAddress1", "Decoder.Source1")]
    [Connect("ReadAddress2", "Decoder.Source2")]
    [Connect("WriteEnable", "Sequencer.WriteEnable")]
    [Connect("WriteAddress", "Sequencer.WriteAddress")]
    [Connect("WriteData", "Sequencer.WriteData")]
    public global::Book.EX117.Hardware Registers;
    [Instance]
    [Connect("Instruction", "Sequencer.Instruction")]
    public global::Book.EX119.Hardware Immediates;
    [Instance]
    [Connect("Operation", "Decoder.Operation")]
    [Connect("A", "Registers.ReadData1")]
    [Connect("B", "Registers.ReadData2")]
    [Connect("ImmediateI", "Immediates.I")]
    [Connect("ImmediateS", "Immediates.S")]
    [Connect("ImmediateB", "Immediates.B")]
    [Connect("ImmediateJ", "Immediates.J")]
    [Connect("IsStore", "DataWrite")]
    public InstructionControl Control;
    [Instance]
    [Connect("Operation", "Control.AluOperation")]
    [Connect("A", "Control.AluA")]
    [Connect("B", "Control.AluB")]
    public global::Book.EX116.Hardware Alu;
    [Instance]
    [Connect("Operation", "Control.FlowOperation")]
    [Connect("PC", "Sequencer.PC")]
    [Connect("A", "Registers.ReadData1")]
    [Connect("B", "Registers.ReadData2")]
    [Connect("Immediate", "Control.FlowImmediate")]
    [Connect("Destination", "Decoder.Destination")]
    public global::Book.EX121.Hardware Flow;
    [Instance]
    [Connect("Size", "Control.Size")]
    [Connect("Store", "Control.IsStore")]
    [Connect("Signed", "Control.SignedLoad")]
    [Connect("Base", "Registers.ReadData1")]
    [Connect("WriteData", "Registers.ReadData2")]
    [Connect("ReadWord", "DataReadData")]
    [Connect("Offset", "Control.Offset")]
    [Connect("Aligned", "DataAddress")]
    [Connect("Mask", "DataMask")]
    [Connect("Positioned", "DataWriteData")]
    public MemoryAccess Memory;
    [Instance]
    [Connect("Operation", "Decoder.Operation")]
    [Connect("PC", "Sequencer.PC")]
    [Connect("AluResult", "Alu.Result")]
    [Connect("UpperImmediate", "Immediates.U")]
    [Connect("FlowNextPC", "Flow.NextPC")]
    [Connect("FlowTarget", "Flow.Target")]
    [Connect("Link", "Flow.Link")]
    [Connect("MemoryAddress", "Memory.Address")]
    [Connect("IsControlFlow", "Control.IsControlFlow")]
    [Connect("IsMemory", "Control.IsMemory")]
    [Connect("IsLoad", "Control.IsLoad")]
    [Connect("FlowMisaligned", "Flow.Misaligned")]
    [Connect("MemoryMisaligned", "Memory.Misaligned")]
    [Connect("MemoryAccessFault", "Memory.AccessFault")]
    public Execution Execute;
}
