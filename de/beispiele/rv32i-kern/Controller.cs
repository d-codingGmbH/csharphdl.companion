using CSharpHDL;
using BookWidths;

namespace Book.LP02;

// Local trap codes, not privileged mcause values:
// 1 instruction alignment, 2 fetch access, 3 illegal, 4 breakpoint,
// 5 load alignment, 6 load access, 7 store alignment, 8 store access, 9 ECALL.
[Module]
public sealed class Controller {
    public Input<Logic4> Clock, Reset, FetchReady, FetchError, DataReady, DataError;
    public Input<Bits<W32>> FetchData, LoadedData, ExecuteValue, ExecuteNextPC,
        ExecuteFaultAddress, EffectiveAddress;
    public Input<Bits<W4>> ExecuteCause;
    public Input<Bits<W5>> Destination;
    public Input<Bits<W6>> Operation;
    public Input<Logic4> IsMemory, IsLoad, WritesRegister, ExecuteHasFaultAddress;
    public Output<Bits<W32>> PC, FetchAddress, Instruction, WriteData;
    public Output<Bits<W5>> WriteAddress;
    public Output<Logic4> FetchValid, DataValid, WriteEnable, TrapValid;
    public Output<Bits<W3>> Phase;
    public Output<Bits<W4>> TrapCause;
    public Output<Bits<W32>> TrapPC, TrapAddress;
    public Output<Logic4> TrapHasAddress;
    public Output<Logic4> Retired, RetireWrite, RetireFence;
    public Output<Bits<W32>> RetirePC, RetireInstruction, RetireNextPC, RetireData;
    public Output<Bits<W5>> RetireDestination;

    // FETCH, DECODE, EXECUTE, MEMORY, BUBBLE, COMMIT, TRAP = 0..6.
    [Initial("000")] public Register<Bits<W3>> State;
    [Initial(
        "00000000000000000000000000000000")] public Register<Bits<W32>> ProgramCounter;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> Word;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> PendingPC;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> PendingValue;
    [Initial("00000")] public Register<Bits<W5>> PendingDestination;
    [Initial("0")] public Register<Logic4> PendingWrite;
    [Initial("0000")] public Register<Bits<W4>> SavedCause;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> SavedTrapPC;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> SavedAddress;
    [Initial("0")] public Register<Logic4> SavedHasAddress;
    [Initial("0")] public Register<Logic4> RetiredQ;
    [Initial("0")] public Register<Logic4> RetireWriteQ;
    [Initial("0")] public Register<Logic4> RetireFenceQ;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> RetirePCQ;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> RetireWordQ;
    [Initial(
        "00000000000000000000000000000000")] public Register<Bits<W32>> RetireNextPCQ;
    [Initial("00000000000000000000000000000000")] public Register<Bits<W32>> RetireDataQ;
    [Initial("00000")] public Register<Bits<W5>> RetireDestinationQ;
    public Signal<Logic4> NewTrap, NewHasAddress, Executing, Committing, DataAccepted,
        FetchAccepted;
    public Signal<Bits<W4>> NewCause;
    public Signal<Bits<W32>> NewAddress;
    public Signal<Bits<W3>> NextPhase;

    [Combinational]
    public void Observe() {
        var reset = Hw.Read(Reset);
        var state = Hw.Q(State);
        Hw.Drive(PC, Hw.Q(ProgramCounter));
        Hw.Drive(FetchAddress, Hw.Q(ProgramCounter));
        Hw.Drive(Instruction, Hw.Q(Word));
        Hw.Drive(Phase, state);
        Hw.Drive(Executing, ~reset & Hw.Equal(state, Hw.U<W3>(2)));
        Hw.Drive(Committing, ~reset & Hw.Equal(state, Hw.U<W3>(5)));
        var aligned = Hw.Equal(Hw.Q(ProgramCounter) & Hw.U<W32>(3), Hw.U<W32>(0));
        var inRom = Hw.Equal(Hw.To<W16>.Slice(Hw.Q(ProgramCounter), 31, 16),
            Hw.U<W16>(0));
        Hw.Drive(FetchValid, ~reset & (Hw.Equal(state, Hw.U<W3>(0)) &
            (aligned & inRom)));
        Hw.Drive(FetchAccepted, Hw.Read(FetchValid) & Hw.Read(FetchReady));
        Hw.Drive(DataValid, ~reset & Hw.Equal(state, Hw.U<W3>(3)));
        Hw.Drive(DataAccepted, Hw.Read(DataValid) & Hw.Read(DataReady));
        Hw.Drive(WriteEnable, Hw.Read(Committing) & Hw.Q(PendingWrite));
        Hw.Drive(WriteAddress, Hw.Q(PendingDestination));
        Hw.Drive(WriteData, Hw.Q(PendingValue));
        Hw.Drive(TrapValid, Hw.Equal(state, Hw.U<W3>(6)));
        Hw.Drive(TrapCause, Hw.Q(SavedCause));
        Hw.Drive(TrapPC, Hw.Q(SavedTrapPC));
        Hw.Drive(TrapAddress, Hw.Q(SavedAddress));
        Hw.Drive(TrapHasAddress, Hw.Q(SavedHasAddress));
        Hw.Drive(Retired, Hw.Q(RetiredQ));
        Hw.Drive(RetireWrite, Hw.Q(RetireWriteQ));
        Hw.Drive(RetireFence, Hw.Q(RetireFenceQ));
        Hw.Drive(RetirePC, Hw.Q(RetirePCQ));
        Hw.Drive(RetireInstruction, Hw.Q(RetireWordQ));
        Hw.Drive(RetireNextPC, Hw.Q(RetireNextPCQ));
        Hw.Drive(RetireData, Hw.Q(RetireDataQ));
        Hw.Drive(RetireDestination, Hw.Q(RetireDestinationQ));
    }

    [Combinational]
    public void DetectTrap() {
        var cause = Hw.U<W4>(0);
        var address = Hw.U<W32>(0);
        var hasAddress = Logic4.Zero;
        if (Hw.Is1(Hw.Equal(Hw.Q(State), Hw.U<W3>(0)))) {
            var aligned = Hw.Equal(Hw.Q(ProgramCounter) & Hw.U<W32>(3),
                Hw.U<W32>(0));
            var inRom = Hw.Equal(Hw.To<W16>.Slice(Hw.Q(ProgramCounter), 31, 16),
                Hw.U<W16>(0));
            var fetchFault = Hw.Read(FetchAccepted) & Hw.Read(FetchError);
            cause = Hw.Mux(~aligned, Hw.U<W4>(1), Hw.Mux(~inRom |
                fetchFault, Hw.U<W4>(2), cause));
            hasAddress = ~Hw.Equal(cause, Hw.U<W4>(0));
            address = Hw.Mux(hasAddress, Hw.Q(ProgramCounter), address);
        }
        if (Hw.Is1(Hw.Read(Executing))) {
            cause = Hw.Read(ExecuteCause);
            address = Hw.Read(ExecuteFaultAddress);
            hasAddress = Hw.Read(ExecuteHasFaultAddress);
        }
        if (Hw.Is1(Hw.Read(DataAccepted) & Hw.Read(DataError))) {
            cause = Hw.Mux(Hw.Read(IsLoad), Hw.U<W4>(6), Hw.U<W4>(8));
            address = Hw.Read(EffectiveAddress);
            hasAddress = Logic4.One;
        }
        Hw.Drive(NewCause, cause);
        Hw.Drive(NewTrap, ~Hw.Read(Reset) & ~Hw.Equal(cause,
            Hw.U<W4>(0)));
        Hw.Drive(NewAddress, address);
        Hw.Drive(NewHasAddress, hasAddress);
    }

    [Combinational]
    public void ChoosePhase() {
        var next = Hw.Q(State);
        if (Hw.Is1(Hw.Read(FetchAccepted))) next = Hw.U<W3>(1);
        if (Hw.Is1(Hw.Equal(Hw.Q(State), Hw.U<W3>(1)))) next = Hw.U<W3>(2);
        if (Hw.Is1(Hw.Read(Executing))) next = Hw.Mux(Hw.Read(IsMemory), Hw.U<W3>(3),
            Hw.U<W3>(5));
        if (Hw.Is1(Hw.Read(DataAccepted))) next = Hw.U<W3>(4);
        if (Hw.Is1(Hw.Equal(Hw.Q(State), Hw.U<W3>(4)))) next = Hw.U<W3>(5);
        if (Hw.Is1(Hw.Read(Committing))) next = Hw.U<W3>(0);
        if (Hw.Is1(Hw.Read(NewTrap))) next = Hw.U<W3>(6);
        Hw.Drive(NextPhase, Hw.Mux(Hw.Read(Reset), Hw.U<W3>(0), next));
    }

    [Clocked(nameof(Clock))]
    public void Advance() {
        Hw.Next(State, Hw.Read(NextPhase));
        Hw.Next(ProgramCounter, Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0),
            Hw.Mux(Hw.Read(Committing), Hw.Q(PendingPC), Hw.Q(ProgramCounter))));
        Hw.Next(Word,
            Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0), Hw.Mux(Hw.Read(FetchAccepted) &
            ~Hw.Read(NewTrap), Hw.Read(FetchData), Hw.Q(Word))));
    }

    [Clocked(nameof(Clock))]
    public void PrepareCommit() {
        var executeOk = Hw.Read(Executing) & ~Hw.Read(NewTrap);
        var loadOk = Hw.Read(DataAccepted) & ~Hw.Read(DataError) &
            Hw.Read(IsLoad);
        Hw.Next(PendingPC, Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0),
            Hw.Mux(executeOk, Hw.Read(ExecuteNextPC), Hw.Q(PendingPC))));
        Hw.Next(PendingValue, Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0),
            Hw.Mux(loadOk, Hw.Read(LoadedData), Hw.Mux(executeOk, Hw.Read(ExecuteValue),
            Hw.Q(PendingValue)))));
        Hw.Next(PendingDestination, Hw.Mux(Hw.Read(Reset), Hw.U<W5>(0),
            Hw.Mux(executeOk, Hw.Read(Destination), Hw.Q(PendingDestination))));
        Hw.Next(PendingWrite, Hw.Mux(Hw.Read(Reset), Logic4.Zero,
            Hw.Mux(executeOk, Hw.Read(WritesRegister), Hw.Q(PendingWrite))));
    }

    [Clocked(nameof(Clock))]
    public void SaveTrap() {
        Hw.Next(SavedCause, Hw.Mux(Hw.Read(Reset), Hw.U<W4>(0),
            Hw.Mux(Hw.Read(NewTrap), Hw.Read(NewCause), Hw.Q(SavedCause))));
        Hw.Next(SavedTrapPC, Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0),
            Hw.Mux(Hw.Read(NewTrap), Hw.Q(ProgramCounter), Hw.Q(SavedTrapPC))));
        Hw.Next(SavedAddress, Hw.Mux(Hw.Read(Reset), Hw.U<W32>(0),
            Hw.Mux(Hw.Read(NewTrap), Hw.Read(NewAddress), Hw.Q(SavedAddress))));
        Hw.Next(SavedHasAddress, Hw.Mux(Hw.Read(Reset), Logic4.Zero,
            Hw.Mux(Hw.Read(NewTrap), Hw.Read(NewHasAddress), Hw.Q(SavedHasAddress))));
    }

    [Clocked(nameof(Clock))]
    public void RecordRetirement() {
        var commit = Hw.Read(Committing);
        var write = Hw.Q(PendingWrite) & ~Hw.Equal(Hw.Q(PendingDestination),
            Hw.U<W5>(0));
        Hw.Next(RetiredQ, commit);
        Hw.Next(RetireWriteQ, commit & write);
        Hw.Next(RetireFenceQ, commit & Hw.Equal(Hw.Read(Operation), Hw.U<W6>(38)));
        Hw.Next(RetirePCQ, Hw.Mux(commit, Hw.Q(ProgramCounter), Hw.Q(RetirePCQ)));
        Hw.Next(RetireWordQ, Hw.Mux(commit, Hw.Q(Word), Hw.Q(RetireWordQ)));
        Hw.Next(RetireNextPCQ, Hw.Mux(commit, Hw.Q(PendingPC), Hw.Q(RetireNextPCQ)));
        Hw.Next(RetireDataQ, Hw.Mux(commit, Hw.Q(PendingValue), Hw.Q(RetireDataQ)));
        Hw.Next(RetireDestinationQ, Hw.Mux(commit, Hw.Mux(write, Hw.Q(PendingDestination),
            Hw.U<W5>(0)), Hw.Q(RetireDestinationQ)));
    }
}
