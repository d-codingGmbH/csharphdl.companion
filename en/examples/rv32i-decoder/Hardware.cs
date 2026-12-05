using CSharpHDL;
using BookWidths;

namespace Book.EX118;

[Module]
public sealed class Hardware {
    // Operation codes 1..40 follow the explicit, ordered cases below; 0 is illegal.
    public Input<Bits<W32>> Instruction;
    public Output<Bits<W6>> Operation;
    public Output<Bits<W5>> Destination, Source1, Source2;
    public Output<Logic4> Legal, Nop, Hint;

    [Combinational]
    public void Decode() {
        var word = Hw.Read(Instruction);
        var opcode = Hw.To<W7>.Slice(word, 6, 0);
        var f3 = Hw.To<W3>.Slice(word, 14, 12);
        var f7 = Hw.To<W7>.Slice(word, 31, 25);
        var rd = Hw.To<W5>.Slice(word, 11, 7);
        var operation = Hw.U<W6>(0);
        var hint = Logic4.Zero;
        // 1: LUI
        var match1 = Hw.Equal(opcode, Hw.U<W7>(55));
        operation = Hw.Mux(match1, Hw.U<W6>(1), operation);
        hint = hint | match1;
        // 2: AUIPC
        var match2 = Hw.Equal(opcode, Hw.U<W7>(23));
        operation = Hw.Mux(match2, Hw.U<W6>(2), operation);
        hint = hint | match2;
        // 3: JAL
        var match3 = Hw.Equal(opcode, Hw.U<W7>(111));
        operation = Hw.Mux(match3, Hw.U<W6>(3), operation);
        // 4: JALR
        var match4 = Hw.Equal(opcode, Hw.U<W7>(103)) & Hw.Equal(f3, Hw.U<W3>(0));
        operation = Hw.Mux(match4, Hw.U<W6>(4), operation);
        // 5: BEQ
        var match5 = Hw.Equal(opcode, Hw.U<W7>(99)) & Hw.Equal(f3, Hw.U<W3>(0));
        operation = Hw.Mux(match5, Hw.U<W6>(5), operation);
        // 6: BNE
        var match6 = Hw.Equal(opcode, Hw.U<W7>(99)) & Hw.Equal(f3, Hw.U<W3>(1));
        operation = Hw.Mux(match6, Hw.U<W6>(6), operation);
        // 7: BLT
        var match7 = Hw.Equal(opcode, Hw.U<W7>(99)) & Hw.Equal(f3, Hw.U<W3>(4));
        operation = Hw.Mux(match7, Hw.U<W6>(7), operation);
        // 8: BGE
        var match8 = Hw.Equal(opcode, Hw.U<W7>(99)) & Hw.Equal(f3, Hw.U<W3>(5));
        operation = Hw.Mux(match8, Hw.U<W6>(8), operation);
        // 9: BLTU
        var match9 = Hw.Equal(opcode, Hw.U<W7>(99)) & Hw.Equal(f3, Hw.U<W3>(6));
        operation = Hw.Mux(match9, Hw.U<W6>(9), operation);
        // 10: BGEU
        var match10 = Hw.Equal(opcode, Hw.U<W7>(99)) & Hw.Equal(f3, Hw.U<W3>(7));
        operation = Hw.Mux(match10, Hw.U<W6>(10), operation);
        // 11: LB
        var match11 = Hw.Equal(opcode, Hw.U<W7>(3)) & Hw.Equal(f3, Hw.U<W3>(0));
        operation = Hw.Mux(match11, Hw.U<W6>(11), operation);
        // 12: LH
        var match12 = Hw.Equal(opcode, Hw.U<W7>(3)) & Hw.Equal(f3, Hw.U<W3>(1));
        operation = Hw.Mux(match12, Hw.U<W6>(12), operation);
        // 13: LW
        var match13 = Hw.Equal(opcode, Hw.U<W7>(3)) & Hw.Equal(f3, Hw.U<W3>(2));
        operation = Hw.Mux(match13, Hw.U<W6>(13), operation);
        // 14: LBU
        var match14 = Hw.Equal(opcode, Hw.U<W7>(3)) & Hw.Equal(f3, Hw.U<W3>(4));
        operation = Hw.Mux(match14, Hw.U<W6>(14), operation);
        // 15: LHU
        var match15 = Hw.Equal(opcode, Hw.U<W7>(3)) & Hw.Equal(f3, Hw.U<W3>(5));
        operation = Hw.Mux(match15, Hw.U<W6>(15), operation);
        // 16: SB
        var match16 = Hw.Equal(opcode, Hw.U<W7>(35)) & Hw.Equal(f3, Hw.U<W3>(0));
        operation = Hw.Mux(match16, Hw.U<W6>(16), operation);
        // 17: SH
        var match17 = Hw.Equal(opcode, Hw.U<W7>(35)) & Hw.Equal(f3, Hw.U<W3>(1));
        operation = Hw.Mux(match17, Hw.U<W6>(17), operation);
        // 18: SW
        var match18 = Hw.Equal(opcode, Hw.U<W7>(35)) & Hw.Equal(f3, Hw.U<W3>(2));
        operation = Hw.Mux(match18, Hw.U<W6>(18), operation);
        // 19: ADDI
        var match19 = Hw.Equal(opcode, Hw.U<W7>(19)) & Hw.Equal(f3, Hw.U<W3>(0));
        operation = Hw.Mux(match19, Hw.U<W6>(19), operation);
        hint = hint | match19;
        // 20: SLTI
        var match20 = Hw.Equal(opcode, Hw.U<W7>(19)) & Hw.Equal(f3, Hw.U<W3>(2));
        operation = Hw.Mux(match20, Hw.U<W6>(20), operation);
        hint = hint | match20;
        // 21: SLTIU
        var match21 = Hw.Equal(opcode, Hw.U<W7>(19)) & Hw.Equal(f3, Hw.U<W3>(3));
        operation = Hw.Mux(match21, Hw.U<W6>(21), operation);
        hint = hint | match21;
        // 22: XORI
        var match22 = Hw.Equal(opcode, Hw.U<W7>(19)) & Hw.Equal(f3, Hw.U<W3>(4));
        operation = Hw.Mux(match22, Hw.U<W6>(22), operation);
        hint = hint | match22;
        // 23: ORI
        var match23 = Hw.Equal(opcode, Hw.U<W7>(19)) & Hw.Equal(f3, Hw.U<W3>(6));
        operation = Hw.Mux(match23, Hw.U<W6>(23), operation);
        hint = hint | match23;
        // 24: ANDI
        var match24 = Hw.Equal(opcode, Hw.U<W7>(19)) & Hw.Equal(f3, Hw.U<W3>(7));
        operation = Hw.Mux(match24, Hw.U<W6>(24), operation);
        hint = hint | match24;
        // 25: SLLI
        var match25 = Hw.Equal(opcode, Hw.U<W7>(19)) &
            Hw.Equal(f3, Hw.U<W3>(1)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match25, Hw.U<W6>(25), operation);
        hint = hint | match25;
        // 26: SRLI
        var match26 = Hw.Equal(opcode, Hw.U<W7>(19)) &
            Hw.Equal(f3, Hw.U<W3>(5)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match26, Hw.U<W6>(26), operation);
        hint = hint | match26;
        // 27: SRAI
        var match27 = Hw.Equal(opcode, Hw.U<W7>(19)) &
            Hw.Equal(f3, Hw.U<W3>(5)) & Hw.Equal(f7, Hw.U<W7>(32));
        operation = Hw.Mux(match27, Hw.U<W6>(27), operation);
        hint = hint | match27;
        // 28: ADD
        var match28 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(0)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match28, Hw.U<W6>(28), operation);
        hint = hint | match28;
        // 29: SUB
        var match29 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(0)) & Hw.Equal(f7, Hw.U<W7>(32));
        operation = Hw.Mux(match29, Hw.U<W6>(29), operation);
        hint = hint | match29;
        // 30: SLL
        var match30 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(1)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match30, Hw.U<W6>(30), operation);
        hint = hint | match30;
        // 31: SLT
        var match31 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(2)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match31, Hw.U<W6>(31), operation);
        hint = hint | match31;
        // 32: SLTU
        var match32 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(3)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match32, Hw.U<W6>(32), operation);
        hint = hint | match32;
        // 33: XOR
        var match33 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(4)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match33, Hw.U<W6>(33), operation);
        hint = hint | match33;
        // 34: SRL
        var match34 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(5)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match34, Hw.U<W6>(34), operation);
        hint = hint | match34;
        // 35: SRA
        var match35 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(5)) & Hw.Equal(f7, Hw.U<W7>(32));
        operation = Hw.Mux(match35, Hw.U<W6>(35), operation);
        hint = hint | match35;
        // 36: OR
        var match36 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(6)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match36, Hw.U<W6>(36), operation);
        hint = hint | match36;
        // 37: AND
        var match37 = Hw.Equal(opcode, Hw.U<W7>(51)) &
            Hw.Equal(f3, Hw.U<W3>(7)) & Hw.Equal(f7, Hw.U<W7>(0));
        operation = Hw.Mux(match37, Hw.U<W6>(37), operation);
        hint = hint | match37;
        // 38: FENCE
        var match38 = Hw.Equal(opcode, Hw.U<W7>(15)) & Hw.Equal(f3, Hw.U<W3>(0));
        operation = Hw.Mux(match38, Hw.U<W6>(38), operation);
        operation = Hw.Mux(Hw.Equal(word, Hw.U<W32>(0x00000073)),
            Hw.U<W6>(39), operation);
        operation = Hw.Mux(Hw.Equal(word, Hw.U<W32>(0x00100073)),
            Hw.U<W6>(40), operation);
        var nop = Hw.Equal(word, Hw.U<W32>(19));
        Hw.Drive(Operation, operation);
        Hw.Drive(Destination, rd);
        Hw.Drive(Source1, Hw.To<W5>.Slice(word, 19, 15));
        Hw.Drive(Source2, Hw.To<W5>.Slice(word, 24, 20));
        Hw.Drive(Legal, ~Hw.Equal(operation, Hw.U<W6>(0)));
        Hw.Drive(Nop, nop);
        Hw.Drive(Hint, ~nop & (hint & Hw.Equal(rd, Hw.U<W5>(0))));
    }
}
