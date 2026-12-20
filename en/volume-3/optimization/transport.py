"""EX-207 through EX-210. Archive layout, confirmed DMA writes, CRC and audio reserve."""
from fractions import Fraction
import struct
import zlib


def sample_rows():
    """Deterministic retained samples, indexed by round and channel."""
    return [(i - 32, 32 - i, -2048 if i % 2 == 0 else 2047, i)
            for i in range(64)]


def archive(rows):
    """Sign-extend to 16 bits, then append four 32-bit statistics per channel."""
    if len(rows) != 64 or any(len(row) != 4 for row in rows):
        raise ValueError('64 rounds of four channels required')
    if any(not -2048 <= x <= 2047 for row in rows for x in row):
        raise ValueError('sample outside signed 12-bit range')
    data = bytearray()
    for row in rows:
        data.extend(struct.pack('<4h', *row))
    for channel in zip(*rows):
        squares = sum(x * x for x in channel)
        data.extend(struct.pack('<iiiI', min(channel), max(channel), sum(channel), squares))
    return bytes(data)


def dma_trace(burst=8, rival=8, wait=0):
    """Closing edges for 144 ordered writes. The rival goes first at every grant."""
    if burst <= 0 or 144 % burst or rival < 0 or wait < 0 or (not rival and wait):
        raise ValueError('invalid burst or rival delay')
    edge = 0
    confirmed = []
    for _ in range(144 // burst):
        if rival:
            edge += 2 + rival + wait
        edge += 2
        for _ in range(burst):
            edge += 1
            confirmed.append(edge)
    return confirmed


def dma_cycles(burst=8, rival=8, wait=0):
    """All eight overhead cycles follow the final write in this experiment."""
    return dma_trace(burst, rival, wait)[-1] + 8


def publish(writes, visible):
    """Events are (offset, 32-bit word, success). Stop on the first failure."""
    bank = bytearray()
    for expected, (offset, word, success) in enumerate(writes):
        if not success or offset != expected or expected >= 144:
            return None
        bank.extend(struct.pack('<I', word))
    if visible and len(bank) == 576:
        return bytes(bank)
    return None


def crc32(data):
    """Reflected CRC-32, one bit at a time."""
    state = 0xFFFFFFFF
    for byte in data:
        for bit in range(8):
            mix = (state ^ (byte >> bit)) & 1
            state >>= 1
            if mix:
                state ^= 0xEDB88320
    return state ^ 0xFFFFFFFF


def accepted_bytes(events):
    """(word, valid low bytes, valid, ready) at each edge, including stalls."""
    data = bytearray()
    for word, count, valid, ready in events:
        if valid and ready:
            if not 1 <= count <= 4:
                raise ValueError('invalid byte count')
            data.extend(word.to_bytes(4, 'little')[:count])
    return bytes(data)


def audio(delay_us):
    """Reads due, old frames left, missed reads, level after the 16-frame refill.

    Time starts just after the read that leaves 16 frames. On a tie the
    next read precedes visibility of the entire delivery. Stop at delivery.
    """
    if delay_us < 0:
        raise ValueError('negative delay')
    due = (Fraction(delay_us) * 48000) // 1_000_000
    left = max(0, 16 - due)
    return due, left, due - (16 - left), left + 16


def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))


def run():
    rows = sample_rows()
    block = archive(rows)
    words = struct.unpack('<144I', block)
    check((len(words), len(block)), (144, 576))
    check(words[:2], (0x0020FFE0, 0x0000F800))
    check(words[124:128], (0xFFE2001E, 0x003EF800, 0xFFE1001F, 0x003F07FF))
    check(list(struct.iter_unpack('<iiiI', block[512:])), [
        (-32, 31, -32, 21856), (-31, 32, 32, 21856),
        (-2048, 2047, -32, 268304416), (0, 63, 2016, 85344)])
    print('EX-207', len(words), 'words,', len(block), 'bytes')

    edges = dma_trace()
    check(edges, [20 * (i // 8) + 13 + i % 8 for i in range(144)])
    costs = (dma_cycles(), dma_cycles(rival=0), dma_cycles(4, 4), dma_cycles(wait=3))
    check(costs, (368, 188, 440, 422))
    writes = [(i, word, True) for i, word in enumerate(words)]
    check(publish(writes, True), block)
    check(publish(writes, False), None)
    check(publish(writes[:-1], True), None)
    check(publish(writes[:-1] + [writes[-2]], True), None)
    check(publish(writes[:-1] + [(143, words[143], False)], True), None)
    print('EX-208', 'cycles', costs, 'last write', edges[-1])

    reordered = rows.copy()
    reordered[62], reordered[63] = rows[63], rows[62]
    swapped = archive(reordered)
    check(swapped, block[:496] + block[504:512] + block[496:504] + block[512:])
    check(swapped[512:], block[512:])

    first = (0x34333231, 4, True, True)
    second = (0x38373635, 4, True, True)
    last = (0xABCDEF39, 1, True, True)
    stall = (second[0], 4, True, False)
    events = [first, stall, stall, second, last]
    digits = accepted_bytes(events)
    check(digits, b'123456789')
    check(accepted_bytes([first, second, last]), digits)
    check(crc32(b'1') ^ 0xFFFFFFFF, 0x7C231048)
    pair = struct.pack('<4h', -1, 2, -2048, 2047)
    check(pair, bytes.fromhex('ff ff 02 00 00 f8 ff 07'))
    for data, expected in [
            (b'', 0), (digits, 0xCBF43926), (pair, 0x2A00780D),
            (digits + bytes(3), 0x77D55834), (block[:512], 0x6A329D58),
            (block, 0x1540DEA5), (swapped, 0xB593F304)]:
        check(crc32(data), expected)
        check(zlib.crc32(data), expected)
        print('EX-209', len(data), 'bytes', f'{expected:08X}')

    for delay, expected in [
            (0, (0, 16, 0, 32)), (250, (12, 4, 0, 20)),
            (300, (14, 2, 0, 18)), (Fraction(1000, 3), (16, 0, 0, 16)),
            (Fraction(2125, 6), (17, 0, 1, 16)), (355, (17, 0, 1, 16))]:
        check(audio(delay), expected)
        print('EX-210', delay, 'us', expected)


if __name__ == '__main__':
    run()
