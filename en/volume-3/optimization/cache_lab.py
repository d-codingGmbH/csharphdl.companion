"""Blocking word cache for EX-205. Run directly with Python 3.10 or later.

Four direct-mapped slots, 16 bytes per line. Each lookup costs one cycle.
A word on the bus adds three cycles, a line adds six, without overlap.
The memory object is shared with the caller. Keep its size constant.
"""
from dataclasses import dataclass, field


@dataclass
class Line:
    tag: int | None = None  # None represents an invalid slot
    dirty: bool = False
    data: bytearray = field(default_factory=lambda: bytearray(16))


class Cache:
    """Little-endian word interface. Maintenance ranges are in bytes."""

    def __init__(self, memory: bytearray, policy="wb", allocate=True):
        if not isinstance(memory, bytearray) or len(memory) % 16 or len(memory) > 2**32:
            raise ValueError("RAM must be a bytearray of complete 16-byte lines")
        if policy not in ("wb", "wt", "bypass") or type(allocate) is not bool:
            raise ValueError("unknown write or allocation policy")
        self.memory = memory
        self.policy = policy
        self.allocate = allocate
        self.lines = [Line() for _ in range(4)]
        self.cycles = self.bus_bytes = self.longest = 0
        self.hits = self.misses = self.fills = self.writebacks = 0

    def _range(self, start, length):
        if (type(start) is not int or type(length) is not int or start < 0
                or length < 0 or start + length > len(self.memory)):
            raise ValueError("invalid byte range")

    def _account(self, before):
        self.longest = max(self.longest, self.cycles - before)

    def _writeback(self, index):
        line = self.lines[index]
        if line.dirty:
            base = (line.tag * 4 + index) * 16
            self.memory[base:base+16] = line.data
            self.cycles += 6
            self.bus_bytes += 16
            self.writebacks += 1
            line.dirty = False

    def _lookup(self, address, store):
        if self.policy == "bypass":
            return None
        tag, index = divmod(address // 16, 4)
        line = self.lines[index]
        if line.tag == tag:
            self.hits += 1
            return line
        self.misses += 1
        if store and not self.allocate:
            return None
        self._writeback(index)
        base = address & ~15
        line.data[:] = self.memory[base:base+16]
        line.tag = tag
        self.fills += 1
        self.cycles += 6
        self.bus_bytes += 16
        return line

    def _access(self, address, value):
        self._range(address, 4)
        if address % 4:
            raise ValueError("unaligned word")
        before = self.cycles
        self.cycles += 1
        line = self._lookup(address, value is not None)
        offset = address % 16
        if value is None:
            source = (self.memory[address:address+4] if line is None
                      else line.data[offset:offset+4])
            word = int.from_bytes(source, "little")
        else:
            word = value
            payload = word.to_bytes(4, "little")
            if line is not None:
                line.data[offset:offset+4] = payload
                line.dirty = self.policy == "wb"
            if line is None or self.policy == "wt":
                self.memory[address:address+4] = payload
        if line is None or (value is not None and self.policy == "wt"):
            self.cycles += 3
            self.bus_bytes += 4
        self._account(before)
        return word

    def read(self, address) -> int:
        return self._access(address, None)

    def write(self, address, value):
        if type(value) is not int or not 0 <= value < 2**32:
            raise ValueError("expected unsigned 32-bit word")
        self._access(address, value)

    def _maintain(self, start, length, clean, drop):
        self._range(start, length)
        if not length:
            return
        for number in range(start // 16, (start + length + 15) // 16):
            before = self.cycles
            self.cycles += 1
            tag, index = divmod(number, 4)
            line = self.lines[index]
            if line.tag == tag:
                if clean:
                    self._writeback(index)
                if drop:
                    line.tag = None
                    line.dirty = False
            self._account(before)

    def clean(self, start, length):
        """Write back modified overlapping lines, keeping their copies valid."""
        self._maintain(start, length, True, False)

    def invalidate(self, start, length):
        """Discard overlapping copies, even if modified. Unsaved data are lost."""
        self._maintain(start, length, False, True)

    def clean_invalidate(self, start, length):
        """Write back and discard in a single pass, charging one lookup per line."""
        self._maintain(start, length, True, True)


def mixed(policy, allocate):
    """Two lines sharing slot zero. Return cache and per-access cycle counts."""
    ram = bytearray(128)
    ram[64:68] = (99).to_bytes(4, "little")
    cache = Cache(ram, policy, allocate)
    costs = []
    for address, value in [(0, 17), (4, 34), (0, None), (8, 51),
                           (64, None), (68, 68), (68, None)]:
        before = cache.cycles
        if value is None:
            expected = {0: 17, 64: 99, 68: 68}[address]
            if cache.read(address) != expected:
                raise AssertionError("incorrect read")
        else:
            cache.write(address, value)
        costs.append(cache.cycles - before)
    before = cache.cycles
    cache.clean(64, 16)
    costs.append(cache.cycles - before)
    if [int.from_bytes(ram[a:a+4], "little") for a in (0, 4, 8, 64, 68)] != [17, 34, 51, 99, 68]:
        raise AssertionError("RAM differs after clean")
    return cache, costs


def updates(policy, allocate, n):
    """Publish the last of n updates. Only write-back needs a final clean."""
    cache = Cache(bytearray(16), policy, allocate)
    for value in range(1, n + 1):
        cache.write(0, value)
    if policy == "wb":
        cache.clean(0, 4)
    if int.from_bytes(cache.memory[:4], "little") != n:
        raise AssertionError("last value not visible in RAM")
    return cache


def main():
    for policy, allocate in [("wb", True), ("wb", False), ("wt", True),
                             ("wt", False), ("bypass", False)]:
        cache, costs = mixed(policy, allocate)
        print(policy, "allocate", allocate, "cycles per operation", costs)
        print("hits", cache.hits, "misses", cache.misses, "fills", cache.fills,
              "writebacks", cache.writebacks, "bytes", cache.bus_bytes,
              "cycles", cache.cycles, "longest", cache.longest)
    for n in (1, 4, 5, 8, 9, 16):
        for policy in ("wb", "wt", "bypass"):
            cache = updates(policy, True, n)
            print("updates", n, policy, "cycles", cache.cycles, "bytes", cache.bus_bytes)


if __name__ == "__main__":
    main()
