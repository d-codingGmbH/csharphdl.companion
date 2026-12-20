"""EX-211/212. Integer schedule in 10 ns units, distinct source and target banks."""
from dataclasses import dataclass
from struct import pack, unpack_from
from zlib import crc32

from signal_path import stream

PERIOD = 10240


def shared_starts(delay=8):
    """One multiplier, fixed 10-cycle arrivals. Include successor across the seam."""
    busy = {10*i+k for i in range(1025) for k in range(2, 10)}
    squares = []
    for i in range(1024):
        if i % 16 < 12:
            continue
        ready = 10*i + 12
        if not 0 <= delay < 10:
            raise BufferError("single pending square")
        slot = ready + delay
        if slot in busy:
            raise ValueError(f"collision at {slot}")
        squares.append(slot)
        busy.add(slot)
    return squares


def archive(samples, groups):
    if len(samples) != 256 or len(groups) != 4:
        raise ValueError("partial block")
    data = bytearray()
    for i, (channel, y) in enumerate(samples):
        if channel != i % 4:
            raise ValueError("channel order")
        data.extend(pack('<h', y))
    for channel, (tag, low, high, total, energy) in enumerate(groups):
        if tag != channel:
            raise ValueError("group order")
        data.extend(pack('<iiiI', low, high, total, energy))
    return bytes(data)


def decode(payload):
    if len(payload) != 576:
        raise ValueError("length")
    flags = 0
    values = unpack_from('<256h', payload)
    for channel, limit in enumerate((71, 0, 0, 0)):
        lane = values[channel::4]
        wanted = (min(lane), max(lane), sum(lane), sum(x*x for x in lane))
        if unpack_from('<iiiI', payload, 512+16*channel) != wanted:
            raise ValueError("summary mismatch")
        if wanted[1] > limit:
            flags |= 1 << channel
    return flags


def frames(count, plan="F"):
    outputs, stats = stream([64, 0, 0, 0] * (256 * count), plan)
    for i, (ch, y, start, finish) in enumerate(outputs):
        if start != 10*i or finish - start > 50:
            raise ValueError(f"sample capacity at {i}")
    for n in range(count):
        raw = outputs[1024*n:1024*(n+1)]
        selected = [(ch, y) for i, (ch, y, _, _) in enumerate(raw) if i % 16 >= 12]
        yield archive(selected, stats[n*4:4*(n+1)])


@dataclass(frozen=True)
class Event:
    seq: int
    bank: int
    notice: int
    release: int
    margin: int
    flags: int
    checksum: int


def schedule(payloads, *, copy=True, memory=None, first_hold=PERIOD, bus=0, cpu=0):
    needed = 4*576 if copy else 2*64
    if memory is not None and memory < needed:
        raise ValueError("insufficient banks")
    if min(bus, cpu, first_hold) < 0:
        raise ValueError("negative cost")
    free = [-1, -1]
    result = []
    for seq, payload in enumerate(payloads):
        bank, start = seq % 2, PERIOD * seq
        if start <= free[bank]:
            raise BufferError(f"bank {bank} still in use at block {seq}")
        # A returned bank becomes available on the following bus edge.
        move = 8 + sum(2 * (2+8) for _ in range(len(payload)//32)) + bus if copy else 0
        evaluate = 14 + 17 * (4+2) + 48*3 + cpu
        notice = start + move + 4*evaluate
        margin = start + (1500 if copy else 1200) - notice
        hold = first_hold if seq == 0 else PERIOD
        free[bank] = notice + (hold if copy else 0)
        # Verification observer only. No checksum or decoding cost charged to LP-02.
        result.append(Event(seq, bank, notice, free[bank], margin, decode(payload),
                            crc32(payload)))
    return result


if __name__ == "__main__":
    data = list(frames(4))
    for config in (dict(copy=False), {}, dict(cpu=21, bus=8), dict(cpu=21, bus=9)):
        print(config)
        for event in schedule(data, **config):
            print(event, f"{event.checksum:08X}")
    try:
        schedule(data, first_hold=19072)
    except BufferError as error:
        print("expected refusal:", error)
    else:
        raise ArithmeticError("overwritten bank")
