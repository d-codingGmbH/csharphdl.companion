"""Receive consecutive A7C1 series, or check a saved capture offline.

python3 receive.py --port DEVICE --output NEW.bin --series 2
python3 receive.py --input NEW.bin

The port path uses POSIX termios. Offline decoding needs only Python.
"""
import argparse
from functools import reduce
import math
from operator import xor
import os
from pathlib import Path
import select
from struct import Struct
import time


MAGIC = b"A7C1"
FRAME = Struct(">4sIBBBBIIIIIIIIII")
WORDS = Struct(">13I")
SERIES = 180
CYCLES = 6_400_000
KEYS = ("index", "repeat", "slot", "mode", "profile", "cycles", "transfers",
        "faults", "nI", "sumI", "nV", "sumV", "nT", "sumT")


def _frame(raw, expected, marker=MAGIC):
    magic, *fields, _ = FRAME.unpack(raw)
    if magic != marker:
        raise ValueError("wrong magic")
    if reduce(xor, WORDS.unpack(raw)) != 0:
        raise ValueError("checksum mismatch")
    row = dict(zip(KEYS, fields, strict=True))
    index = row["index"]
    if expected is None:
        if index % SERIES:
            raise ValueError(f"unaligned first index {index}")
    elif index != expected:
        raise ValueError(f"index {index}, expected {expected}")
    repeat = index // 15 % 12
    mode = index // 5 % 3
    slot = index % 5
    profile = ((0, 1, 0, 2, 0), (0, 2, 0, 1, 0))[repeat % 2][slot]
    transfers = (0, CYCLES // 4, CYCLES)[profile] if mode else 0
    for field, value in (("repeat", repeat), ("slot", slot), ("mode", mode),
                         ("profile", profile), ("cycles", CYCLES),
                         ("transfers", transfers), ("faults", 0)):
        if row[field] != value:
            raise ValueError(f"index {index}: {field}={row[field]}, expected {value}")
    for channel in "IVT":
        n = row["n" + channel]
        if not 0 < n <= CYCLES or row["sum" + channel] > n * 4095:
            raise ValueError(f"index {index}: invalid ADC count or sum for {channel}")
    if row["nI"] + row["nV"] + row["nT"] > CYCLES:
        raise ValueError(f"index {index}: more conversions than clock edges")
    return row


def decode(data: bytes, *, marker=MAGIC) -> list[dict]:
    """Strictly validate the entire file. No skipping or resync after capture."""
    if not data or len(data) % (SERIES * FRAME.size):
        raise ValueError("expected complete 180-frame series")
    result = []
    for pos in range(0, len(data), FRAME.size):
        expected = result[-1]["index"] + 1 if result else None
        result.append(_frame(data[pos:pos + FRAME.size], expected, marker))
    return result


def capture(chunks, series, *, marker=MAGIC):
    """Discard a partial first series, then require an uninterrupted recording."""
    if series < 1:
        raise ValueError("series must be positive")
    pending = bytearray()
    recording = bytearray()
    expected = None
    for chunk in chunks:
        pending.extend(chunk)
        while len(pending) >= FRAME.size:
            if expected is None:
                start = pending.find(marker)
                if start < 0:
                    # Keep any possible prefix of a marker split across reads.
                    del pending[:-(len(marker) - 1)]
                    break
                del pending[:start]
                if len(pending) < FRAME.size:
                    break
                words = WORDS.unpack_from(pending)
                if reduce(xor, words) != 0:
                    del pending[0]
                    continue
                if words[1] % SERIES:
                    del pending[:FRAME.size]
                    continue
            raw = pending[:FRAME.size]
            del pending[:FRAME.size]
            row = _frame(raw, expected, marker)
            expected = row["index"] + 1
            recording.extend(raw)
            if len(recording) == series * SERIES * FRAME.size:
                return bytes(recording)
    raise ValueError("incomplete UART capture")


def _chunks(fd, deadline):
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
            raise TimeoutError("UART capture timed out")
        try:
            chunk = os.read(fd, 4096)
        except BlockingIOError:
            continue
        if not chunk:
            raise OSError("UART disconnected")
        yield chunk


def receive(port, series, timeout, *, marker=MAGIC):
    """Read 115200 baud, 8 data bits, no parity, 1 stop bit, no flow control."""
    import termios

    fd = os.open(port, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        prior = termios.tcgetattr(fd)
        cc = prior[6].copy()
        cc[termios.VMIN], cc[termios.VTIME] = 1, 0
        flags = termios.CLOCAL | termios.CREAD | termios.CS8
        settings = [0, 0, flags, 0, termios.B115200, termios.B115200, cc]
        termios.tcsetattr(fd, termios.TCSAFLUSH, settings)
        try:
            return capture(_chunks(fd, time.monotonic() + timeout), series, marker=marker)
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, prior)
    except termios.error as error:
        raise OSError(f"cannot configure {port}: {error}") from error
    finally:
        os.close(fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--port", help="UART device path")
    source.add_argument("--input", type=Path, help="check an existing binary capture")
    parser.add_argument("--output", type=Path, help="new capture file for --port")
    parser.add_argument("--series", type=int, help="number of complete 180-frame series")
    parser.add_argument("--timeout", type=float, help="total seconds including alignment")
    args = parser.parse_args(argv)
    if args.series is not None and args.series < 1:
        parser.error("--series must be positive")
    try:
        if args.input is not None:
            if args.output is not None or args.timeout is not None:
                parser.error("--output and --timeout require --port")
            rows = decode(args.input.read_bytes())
            if args.series is not None and len(rows) != args.series * SERIES:
                parser.error("unexpected number of series")
        else:
            if args.output is None:
                parser.error("--port requires --output")
            if os.path.lexists(args.output):
                parser.error("output already exists")
            count = args.series or 1
            timeout = args.timeout
            if timeout is None:
                # A full series may elapse before the first aligned index.
                timeout = (count + 1) * SERIES * 0.080 + 5.0
            if not math.isfinite(timeout) or timeout <= 0:
                parser.error("--timeout must be positive and finite")
            data = receive(args.port, count, timeout)
            rows = decode(data)
            with args.output.open("xb") as target:
                target.write(data)
    except (OSError, ValueError, OverflowError) as error:
        parser.error(str(error))
    print(f"series={len(rows) // SERIES} frames={len(rows)} "
          f"first={rows[0]['index']} last={rows[-1]['index']}")


if __name__ == "__main__":
    main()
