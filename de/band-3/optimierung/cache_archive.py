"""EX-205/207. CPU produces the same 576-byte archive under five write policies."""
from dataclasses import dataclass
from struct import iter_unpack
from zlib import crc32

from cache_lab import Cache
from transport import archive, sample_rows

POLICIES = (("bypass", False), ("wt", False), ("wt", True),
            ("wb", False), ("wb", True))


def stores(rows, checkpoint):
    for i, row in enumerate(rows):
        for j in (0, 2):
            lo, hi = row[j:j + 2]
            yield 8*i + 2*j, (lo & 65535) + ((hi & 65535) << 16)
    for k, lane in enumerate(zip(*rows)):
        low = high = lane[0]
        total = energy = 0
        for i, x in enumerate(lane):
            low, high = min(low, x), max(high, x)
            total += x
            energy += x*x
            if checkpoint or i == len(lane) - 1:
                for j, v in enumerate((low, high, total, energy)):
                    yield 512 + 16*k + 4*j, v & 0xFFFFFFFF


@dataclass(frozen=True)
class Result:
    stores: int
    traffic: int
    cycles: int
    longest: int
    clean_cycles: int
    stale_words: int
    checksum: int


def run(rows, policy, allocate, checkpoint=False, *, base=16, omit_clean=False):
    expected = archive(rows)
    if base < 0 or base % 16:
        raise ValueError("use complete, aligned lines")
    backing = bytearray([0xA5]) * (base + len(expected) + 16)
    cache = Cache(backing, policy, allocate)
    count = 0
    for a, v in stores(rows, checkpoint):
        cache.write(base + a, v)
        count += 1
    end = base + len(expected)
    stale = sum(a != b for a, b in zip(iter_unpack("<I", backing[base:end]),
                                       iter_unpack("<I", expected)))
    before = cache.cycles
    if policy == "wb" and not omit_clean:
        cache.clean(base, len(expected))
    # A separate, non-snooping reader sees backing memory, never the CPU's copy.
    if backing[:base] + backing[end:] != b"\xa5" * (base + 16):
        raise ValueError("overrun")
    if backing[base:end] != expected:
        raise ValueError("archive not visible at handoff")
    return Result(count, cache.bus_bytes, cache.cycles, cache.longest,
                  cache.cycles - before, stale, crc32(backing[base:end]))


if __name__ == "__main__":
    for checkpoint in (False, True):
        for policy, allocate in POLICIES:
            print(policy, allocate, run(sample_rows(), policy, allocate, checkpoint))
