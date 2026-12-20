"""EX-167/168. Registered RAM reads, same-edge writes and reset priority."""
INPUTS = ('Clock', 'Reset', 'ReadEnable', 'WriteEnable',
          'ReadAddress', 'WriteAddress', 'WriteData')
MODELS = (('TableEight', 8, False), ('TableDeep', 1024, False),
          ('TableForward', 1024, True))


def vectors(depth, write_first=False, clear_all=False):
    """Two complete port samples per edge. A missing image starts unknown."""
    if depth not in (8, 1024):
        raise ValueError('unsupported table depth')
    width = (depth - 1).bit_length()
    zero, unknown = '00000000', 'XXXXXXXX'
    cells = [zero if depth == 8 or clear_all else unknown] * depth
    value = zero if clear_all else unknown
    rows = []

    def step(read=None, write=None, data=0, reset=False):
        nonlocal value
        pins = dict(Reset=str(int(reset)), ReadEnable=str(int(read is not None)),
                    WriteEnable=str(int(write is not None)),
                    ReadAddress=format(read or 0, f'0{width}b'),
                    WriteAddress=format(write or 0, f'0{width}b'),
                    WriteData=f'{data:08b}')
        rows.append(dict(Clock='0', **pins, Value=value))
        if reset:
            value = zero
            if clear_all:
                cells[:] = [zero] * depth
        else:
            if read is not None:
                if write_first and read == write:
                    value = pins['WriteData']
                else:
                    value = cells[read]
            if write is not None:
                cells[write] = pins['WriteData']
        rows.append(dict(Clock='1', **pins, Value=value))

    top = depth - 1
    step(read=0)
    step(read=top)
    step(write=0, data=0x12)
    step(read=0, write=top, data=0x34)
    step(read=top, write=top, data=0x56)
    step(read=top)
    step(write=0, data=0x78)
    step(data=0xCC)
    step(read=0)
    step(read=top, write=0, data=0xFF, reset=True)
    step(read=0)
    step(read=top)
    step(read=0, write=0, data=0xA5)
    step(read=0)
    step(reset=True)
    step(read=0)

    # Exercise every address line individually and both sides of the
    # midpoint. Read in reverse so a bad address cannot pass by forwarding.
    addresses = (range(1, 7) if depth == 8 else
                 [1 << i for i in range(width)] + [511, 513])
    for i, address in enumerate(addresses):
        step(write=address, data=0x80 + i)
    for address in reversed(addresses):
        step(read=address)
    return rows


def cases():
    for name, depth, forward in MODELS:
        yield name + '.cs', 'Book.EX167.' + name, INPUTS, vectors(depth, forward)


def check(depth, rows, write_first=False, clear_all=False):
    """Compare against hand-derived bytes, independent of the array model."""
    initial = 0 if depth == 8 or clear_all else None
    low = 0 if clear_all else 0x78
    high = 0 if clear_all else 0x56
    count = 6 if depth == 8 else 12
    start = 0 if clear_all else None
    after = [
        initial, initial, initial, 0x12,
        0x56 if write_first else 0x34, 0x56, 0x56, 0x56,
        0x78, 0, low, high, 0xA5 if write_first else low,
        0xA5, 0, 0 if clear_all else 0xA5,
    ]
    after += [after[-1]] * count
    after.extend(reversed(range(0x80, 0x80 + count)))
    if len(rows) != 2 * len(after):
        raise ValueError('incomplete RAM trace')
    for index, value in enumerate(after):
        for phase, expected in enumerate((start, value)):
            pins = rows[2 * index + phase]
            bits = 'XXXXXXXX' if expected is None else f'{expected:08b}'
            if pins['Clock'] != str(phase) or pins['Value'] != bits:
                raise ValueError('RAM trace mismatch', index, phase, bits, pins)
        start = value


def run():
    for name, depth, forward in MODELS:
        rows = vectors(depth, forward)
        check(depth, rows, forward)
        print(name, len(rows) // 2, 'edges, first collision', rows[9]['Value'])
        # A wrong collision contract first disagrees right after edge four.
        try:
            check(depth, rows, not forward)
        except ValueError as error:
            if error.args[1:3] != (4, 1):
                raise
        else:
            raise AssertionError('collision difference was missed')


if __name__ == '__main__':
    run()
