from programs import EBREAK, i, li, r, s

BASE = 0x10000000
DEST = 0x400
NOTICE = 0x700
LENGTH = 576
CORE = "LP-02-C"


def firmware(copy):
    # x1 addresses both banks. All offsets fit the signed 12-bit immediate.
    program = [li(1, BASE)[0]]
    if copy:
        for offset in range(0, LENGTH, 4):
            program.extend([i(3, 4, 2, 1, offset), s(1, 4, 2, DEST + offset)])
    # x2 holds sequence 1 in bits 31..4, x3 is the channel 0 limit.
    program.extend([i(0x13, 2, 0, 0, 16), i(0x13, 3, 0, 0, 71)])
    delays = {}
    for channel in range(4):
        for field in range(4):
            offset = DEST + 512 + 16 * channel + 4 * field
            delays[4 * len(program)] = 2
            program.append(i(3, 4 + field, 2, 1, offset))
        # SLT x8, limit, max / SLLI x8, x8, channel / OR x2, x2, x8
        program.extend([r(8, 3 if channel == 0 else 0, 5, 2),
                        i(0x13, 8, 1, 8, channel), r(2, 2, 8, 6)])
    report = 4 * len(program)
    delays[report] = 2
    return program + [s(1, 2, 2, NOTICE), EBREAK], delays, report
