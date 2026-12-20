"""EX-199/200. Compare three in-order pipelines with an untimed RV32I interpreter.

Run with Python 3.10 or later. No binary decoder, branches, traps or devices.
Instructions use (opcode, destination or store data register, base or source,
second source for add, otherwise signed immediate). Wait keys are instruction
indices starting at zero. A wait of two rejects the first two bus offers.
"""
import argparse
from dataclasses import dataclass, field
from fractions import Fraction


MASK = (1 << 32) - 1
STAGES = {2: "FX", 3: "FXM", 5: "FRXMW"}
RAM = {256: 41, 260: 0, 264: 0}
BASE = (("addi", 5, 0, 9), ("lw", 5, 1, 0), ("add", 6, 5, 2), ("sw", 6, 1, 4))
WAIT = (("addi", 2, 0, 7), *BASE[1:])
CHAIN = (("lw", 0, 1, 0), ("addi", 3, 0, -1), ("lw", 5, 1, 0),
         ("add", 4, 3, 2), ("add", 6, 5, 2), ("sw", 6, 1, 4),
         ("lw", 7, 1, 4), ("sw", 7, 1, 8))


def groups(n):
    if not 1 <= n <= 256:
        raise ValueError("signed 12-bit offsets required")
    code, ram = [], {}
    for k in range(n):
        offset = 8 * k
        ram.update({256 + offset: 41, 260 + offset: 0})
        code.extend([BASE[0], ("lw", 5, 1, offset), BASE[2], ("sw", 6, 1, offset + 4)])
    return tuple(code), ram


def validate(program, ram, waits):
    if not program:
        raise ValueError("empty program")
    for op, d, a, b in program:
        if op not in ("add", "addi", "lw", "sw"):
            raise ValueError("opcode")
        if not (0 <= d < 32 and 0 <= a < 32 and
                (0 <= b < 32 if op == "add" else -2048 <= b < 2048)):
            raise ValueError("register or immediate")
    for address, word in ram.items():
        if address % 4 or not 0 <= address <= MASK or not 0 <= word <= MASK:
            raise ValueError("RAM image")
    for i, count in waits.items():
        if (type(i) is not int or i not in range(len(program)) or program[i][0] not in ("lw", "sw")
                or type(count) is not int or count < 0):
            raise ValueError("wait schedule")


def reference(program, ram=RAM):
    """Return all registers, final memory, retirements and accepted bus events."""
    validate(program, ram, {})
    regs, memory = [0, 256, 1] + [0] * 29, dict(ram)
    commits, bus = [], []
    for i, (op, d, a, b) in enumerate(program):
        if op == "add":
            value = (regs[a] + regs[b]) % (1 << 32)
        elif op == "addi":
            value = (regs[a] + b) % (1 << 32)
        else:
            address = (regs[a] + b) % (1 << 32)
            if address not in memory:
                raise ValueError("unaligned or unmapped word")
            if op == "sw":
                memory[address] = regs[d]
            value = memory[address]
            bus.append((i, op, address, value))
        dest = d if op != "sw" and d else None
        if dest is not None:
            regs[dest] = value
        commits.append((i, dest, value if dest is not None else None))
    return regs, memory, commits, bus


def sources(insn):
    op, d, a, b = insn
    if op == "sw":
        return a, d
    if op == "add":
        return a, b
    return (a,)


def load_use(older, younger):
    if older is None or younger is None:
        return False
    op, rd, _, _ = older
    return op == "lw" and rd != 0 and rd in sources(younger)


@dataclass
class Run:
    regs: list
    memory: dict
    trace: list = field(default_factory=list)    # one tuple per cycle, in stage order
    retired: list = field(default_factory=list)  # cycle, index, destination, value
    offers: list = field(default_factory=list)   # cycle, index, op, address, data, ready

    @property
    def cycles(self):
        return len(self.trace)

    @property
    def cpi(self):
        return Fraction(self.cycles, len(self.retired))

    def effects(self):
        commits = [event[1:] for event in self.retired]
        transfers = [row[1:-1] for row in self.offers if row[-1]]
        return self.regs, self.memory, commits, transfers


def run(program, depth, waits=None, ram=RAM):
    """Advance the occupied stages once per cycle. None represents an empty slot."""
    remaining = {} if waits is None else dict(waits)
    validate(program, ram, remaining)
    if depth not in STAGES:
        raise ValueError("depth")
    out = Run([0] * 32, dict(ram))
    out.regs[1:3] = [256, 1]
    result, address, data = {}, {}, {}
    f, r, x, m, w = 0, None, None, None, None

    def insn(i):
        return None if i is None else program[i]

    def destination(i):
        if i is None or program[i][0] == "sw":
            return None
        return program[i][1] or None

    def operand(src):
        if src == 0:
            return 0
        for older in (m, w):
            if destination(older) == src:
                if older == m and program[older][0] == "lw":
                    raise AssertionError("consumed a load before its response edge")
                return result[older]
        return out.regs[src]

    def execute(i):
        op, d, a, b = program[i]
        total = (operand(a) + (operand(b) if op == "add" else b)) & MASK
        if op in ("add", "addi"):
            result[i] = total
        else:
            address[i] = total
            if op == "sw":
                data[i] = operand(d)

    def transfer(i):
        op, addr = program[i][0], address[i]
        if addr not in out.memory:
            raise ValueError("unaligned or unmapped word")
        ready = remaining.get(i, 0) == 0
        word = data[i] if op == "sw" else out.memory[addr] if ready else None
        out.offers.append((out.cycles, i, op, addr, word, ready))
        if not ready:
            remaining[i] -= 1
            return False
        if op == "sw":
            out.memory[addr] = word
        else:
            result[i] = word
        return True

    def retire(i):
        if i is not None:
            d = destination(i)
            value = None if d is None else result[i]
            if d is not None:
                out.regs[d] = value
            out.retired.append((out.cycles, i, d, value))

    while any(i is not None for i in (f, r, x, m, w)):
        slots = dict(F=f, R=r, X=x, M=m, W=w)
        out.trace.append(tuple(slots[s] for s in STAGES[depth]))
        if depth == 2:
            if x is not None:
                if x not in address:
                    execute(x)
                    if x in address:  # second X phase starts next cycle
                        continue
                elif not transfer(x):
                    continue
                retire(x)
        else:
            if m in address and not transfer(m):
                retire(w)  # W drains once. All younger slots hold.
                w = None
                continue
            if depth == 3 and load_use(insn(m), insn(x)):
                retire(m)
                m = None  # keep F and X, read loaded value next cycle
                continue
            if x is not None:
                execute(x)
            if depth == 3:
                retire(m)
                m = x
            else:
                retire(w)
                w, m = m, x
                if load_use(insn(x), insn(r)):
                    x = None  # hold F and R while advancing the load
                    continue
                x, r = r, f
        if depth != 5:
            x = f
        f = f + 1 if f is not None and f + 1 < len(program) else None
    if out.effects() != reference(program, ram):
        raise AssertionError("architectural effects differ")
    return out


def break_even(candidate, baseline):
    """Return candidate frequency / baseline frequency for equal elapsed time."""
    return Fraction(candidate.cycles, baseline.cycles)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="store_true", help="print stage and port events")
    args = parser.parse_args()
    eight, image = groups(8)
    for name, program, waits, ram in (("base", BASE, {}, RAM),
                                      ("wait", WAIT, {1: 2, 3: 3}, RAM),
                                      ("chain", CHAIN, {}, RAM),
                                      ("eight", eight, {}, image)):
        runs = {d: run(program, d, waits, ram) for d in STAGES}
        for depth, trial in runs.items():
            print(name, STAGES[depth], "cycles", trial.cycles, "CPI", trial.cpi,
                  "tie vs FX", break_even(trial, runs[2]))
            if args.trace:
                for t, row in enumerate(trial.trace, 1):
                    print(t, *("-" if i is None else i for i in row))
                for offer in trial.offers:
                    print("bus", *offer)


if __name__ == "__main__":
    main()
