"""Behavioral defects injected into real source before generation/compilation."""
MUTANTS=[
 dict(name='alu-add-as-xor',path='rv32i-alu/Hardware.cs',old='var result = a + b;',new='var result = a ^ b;',cases=['alu-ADD-1']),
 dict(name='x0-write-enabled',path='rv32i-register-file/Hardware.cs',old='Hw.Not(Hw.Equal(Hw.Read(WriteAddress), Hw.U<W5>(0)))',new='Logic4.One',cases=['x0-ALU']),
 dict(name='trap-does-not-stop',path='rv32i-core/Controller.cs',old='if (Hw.Is1(Hw.Read(NewTrap))) next = Hw.U<W3>(6);',new='// Deliberate mutation: ignore trap.',cases=['illegal-0']),
 dict(name='PC-advances-while-stalled',path='rv32i-core/Controller.cs',old='Hw.Mux(Hw.Read(Committing), Hw.Q(PendingPC), Hw.Q(ProgramCounter))',new='Hw.Mux(Hw.Read(DataValid), Hw.Q(ProgramCounter) + Hw.U<W32>(4), Hw.Mux(Hw.Read(Committing), Hw.Q(PendingPC), Hw.Q(ProgramCounter)))',cases=['store-SW-lane0']),
 dict(name='response-error-ignored',path='rv32i-core/Controller.cs',old='if (Hw.Is1(Hw.Read(DataAccepted) & Hw.Read(DataError)))',new='if (Hw.Is1(Logic4.Zero))',cases=['data-error-load']),
 dict(name='wait-request-abandoned',path='rv32i-core/Controller.cs',old='if (Hw.Is1(Hw.Read(DataAccepted))) next = Hw.U<W3>(4);',new='if (Hw.Is1(Hw.Read(DataValid))) next = Hw.U<W3>(4);',cases=['store-SW-lane0']),
 dict(name='fault-address-rounded-down',path='rv32i-core/Controller.cs',old='address = Hw.Read(EffectiveAddress);',new='address = Hw.Read(EffectiveAddress) & Hw.U<W32>(0xfffffffc);',cases=['data-error-byte']),
 dict(name='jalr-bit-zero-not-cleared',path='rv32i-control-flow-reference/Hardware.cs',old='target = Hw.Mux(jalr, target & Hw.U<W32>(0xfffffffe), target);',new='target = target;',cases=['JALR-old-rd-source']),
 dict(name='signed-load-zero-extended',path='rv32i-core/MemoryAccess.cs',old='var byteResult = Hw.Mux(Hw.Read(Signed),\n            Hw.AsUnsigned(Hw.To<W32>.SignExtend(Hw.AsSigned(byteValue))),\n            Hw.To<W32>.ZeroExtend(byteValue));',new='var byteResult = Hw.To<W32>.ZeroExtend(byteValue);',cases=['load-LB-lane0']),
 dict(name='byte-lanes-reversed',path='rv32i-core/MemoryAccess.cs',old='Hw.Drive(Mask, Hw.ShiftLeft(mask, lane));',new='Hw.Drive(Mask, Hw.ShiftLeft(mask, lane ^ Hw.U<W2>(3)));',cases=['store-SB-lane0']),
 dict(name='fetch-data-overwrites-pending-word',path='rv32i-core/Controller.cs',old='Hw.Read(FetchAccepted) &\n            ~Hw.Read(NewTrap)',new='Logic4.One',cases=['smoke-addi']),
 dict(name='load-x0-skips-access',path='rv32i-core/Controller.cs',old='Hw.Drive(DataValid, ~reset & Hw.Equal(state, Hw.U<W3>(3)));',new='Hw.Drive(DataValid, ~reset & (Hw.Equal(state, Hw.U<W3>(3)) & ~Hw.Equal(Hw.Read(Destination), Hw.U<W5>(0))));',cases=['MMIO-output-x0']),
 dict(name='held-valid-accepted-twice',path='rv32i-core/SystemBus.cs',old='Hw.Mux(Hw.Read(Accepted),\n            Logic4.Zero,',new='Hw.Mux(Hw.Read(Accepted), Logic4.One,',bus=True),
 dict(name='W1C-beats-hardware-set',path='rv32i-core/SystemBus.cs',old='Hw.Read(Event) | Hw.Q(EventBit) & ~Hw.Read(ClearEvent)',new='(Hw.Read(Event) | Hw.Q(EventBit)) & ~Hw.Read(ClearEvent)',cases=['EVENTS-set-wins']),
 dict(name='memory-request-ignores-reset-valid',path='rv32i-core/SystemBus.cs',old='Hw.Drive(MemoryValid, Hw.Read(Gate) & (memory & ~bad));',new='Hw.Drive(MemoryValid, memory & ~bad);',cases=['smoke-addi']),
]


def run_mutants(dotnet,cases):
    from transport import Native
    from verify import Run,Mismatch
    from bus_checks import run_bus
    by_name={c['name']:c for c in cases};records=[]
    for mutant in MUTANTS:
        configuration={'path':mutant['path'],'from':mutant['old'],'to':mutant['new']}
        if mutant.get('bus'):configuration['subset']=['csharp-hdl/Widths.cs','rv32i-core/SystemBus.cs']
        detected=False;finding=None
        # A compile/runtime infrastructure failure is not a successful behavior test.
        with Native(dotnet,configuration) as native:
            try:
                if mutant.get('bus'):run_bus(native)
                else:
                    for name in mutant['cases']:Run(native,{**by_name[name],'max_cycles':250}).execute()
            except Mismatch as error:detected=True;finding=str(error)
        if not detected:raise RuntimeError('Undetected real-source mutation: '+mutant['name'])
        records.append(dict(name=mutant['name'],path=mutant['path'],mutatedSourceSha256=native.ready['sourceHashes'][mutant['path']],detected=True,finding=finding))
        print('CONTROL',mutant['name'],'detected',flush=True)
    return records
