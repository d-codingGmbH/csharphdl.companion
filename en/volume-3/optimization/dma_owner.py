"""EX-208. CPU as DMA receiver, with a non-coherent cache. Run with Python 3.10+."""
from dataclasses import dataclass
from struct import pack_into, unpack_from, iter_unpack

from cache_lab import Cache
from transport import archive, sample_rows

WORDS = 144
SIZE = 4 * WORDS
LEFT, RIGHT = 0x13579BDF, 0x2468ACE0


def block(sequence):
    """Distinguish three transfers even at the first and last word."""
    return archive([(a + sequence, b, c, d + sequence) for a, b, c, d in sample_rows()])


def stale_read(policy="wb"):
    ram = bytearray(SIZE)
    cpu = Cache(ram, policy=policy)
    old = cpu.read(0)
    ram[:] = block(0)
    stale = cpu.read(0)
    cpu.invalidate(0, SIZE)
    return old, stale, cpu.read(0)


def eviction(prepare):
    ram = bytearray(2 * SIZE)
    cpu = Cache(ram)
    cpu.write(12, 0x12345678)
    if prepare:
        cpu.clean_invalidate(0, SIZE)
    ram[:SIZE] = block(0)
    before = unpack_from("<4I", ram)
    cost, traffic = cpu.cycles, cpu.bus_bytes
    cpu.read(SIZE)  # Touch the first word of the other bank.
    return before, unpack_from("<4I", ram), cpu.cycles - cost, cpu.bus_bytes - traffic


def neighbours(mode):
    """Two DMA words share a line with CPU data at both ends."""
    if mode not in ("discard", "late", "handoff", "race"):
        raise ValueError("unknown mode")
    ram = bytearray(16)
    cpu = Cache(ram)
    cpu.write(0, LEFT)
    cpu.write(12, RIGHT)
    if mode in ("handoff", "race"):
        cpu.clean_invalidate(4, 8)
    if mode == "race":
        cpu.write(0, LEFT + 1)  # Illicit access while DMA owns the line.
    ram[4:12] = block(0)[:8]
    if mode in ("late", "race"):
        cpu.clean(4, 8)
    cpu.invalidate(4, 8)
    return tuple(cpu.read(n) for n in range(0, 16, 4))


@dataclass
class Bank:
    state: str = "free"
    sequence: int = -1
    count: int = 0


class Receiver:
    """Two aligned banks. Control records live outside the cached data region."""

    def __init__(self):
        self.ram = bytearray(2 * SIZE)
        self.cpu = Cache(self.ram)
        self.banks = (Bank(), Bank())
        self.sequence = 0

    def begin(self, number):
        if number not in (0, 1):
            raise ValueError("bank number")
        bank = self.banks[number]
        if bank.state != "free":
            raise ValueError("bank occupied")
        self.cpu.clean_invalidate(number * SIZE, SIZE)
        bank.sequence = self.sequence
        self.sequence += 1
        bank.state, bank.count = "dma", 0
        return number, bank.sequence

    def _expect(self, token, state):
        number, sequence = token
        if number not in (0, 1) or sequence != self.banks[number].sequence:
            raise ValueError("stale notification")
        bank = self.banks[number]
        if bank.state != state:
            raise ValueError("ownership")
        return bank, number * SIZE

    def confirm(self, token, index, value, ok=True):
        bank, base = self._expect(token, "dma")
        if not ok or index != bank.count or bank.count == WORDS:
            bank.state = "quarantine"
            raise ValueError("write rejected")
        pack_into("<I", self.ram, base + 4 * index, value)
        bank.count += 1

    def publish(self, token, visible):
        bank, _ = self._expect(token, "dma")
        if bank.count != WORDS or not visible:
            raise ValueError("not ready")
        bank.state = "ready"

    def take(self, token):
        bank, base = self._expect(token, "ready")
        self.cpu.invalidate(base, SIZE)
        bank.state, bank.count = "cpu", 0

    def read(self, token, count):
        bank, base = self._expect(token, "cpu")
        if type(count) is not int or count < 0 or bank.count + count > WORDS:
            raise ValueError("read count")
        data = bytearray()
        for _ in range(count):
            value = self.cpu.read(base + 4 * bank.count)
            data.extend(value.to_bytes(4, "little"))
            bank.count += 1
        return bytes(data)

    def release(self, token):
        bank, _ = self._expect(token, "cpu")
        if bank.count != WORDS:
            raise ValueError("incomplete read")
        bank.state = "free"


def deliver(receiver, number):
    token = receiver.begin(number)
    for index, (word,) in enumerate(iter_unpack("<I", block(token[1]))):
        receiver.confirm(token, index, word)
    receiver.publish(token, visible=True)
    return token


def run():
    receiver = Receiver()
    first = deliver(receiver, 0)
    receiver.take(first)
    samples = receiver.read(first, 128)
    second = deliver(receiver, 1)
    result0 = samples + receiver.read(first, 16)
    receiver.release(first)
    receiver.take(second)
    third = deliver(receiver, 0)
    result1 = receiver.read(second, 144)
    receiver.release(second)
    receiver.take(third)
    result2 = receiver.read(third, 144)
    receiver.release(third)
    results = (result0, result1, result2)
    if results != tuple(block(i) for i in range(3)):
        raise ValueError("mixed blocks")
    return results


if __name__ == "__main__":
    def show(words):
        return " ".join(f"{word:08X}" for word in words)

    for policy in ("wb", "wt", "bypass"):
        print(policy, show(stale_read(policy)))
    for prepare in (False, True):
        before, after, cost, traffic = eviction(prepare)
        print("prepared", prepare, show(before), "->", show(after), cost, traffic)
    for mode in ("discard", "late", "handoff", "race"):
        print(mode, show(neighbours(mode)))
    for i, data in enumerate(run()):
        print("bank", i % 2, "sequence", i, show(unpack_from("<I", data)),
              unpack_from("<I", data, SIZE - 4)[0])
