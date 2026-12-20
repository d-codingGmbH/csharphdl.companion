"""EX-222-D2. Analytical prediction. Never read a simulated trace or route."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.extend([str(HERE.parent / "optimierung"), str(HERE.parents[1] / "beispiele/rv32i-kern")])
from archive_cpu import firmware
from fir_vectors import TAPS, reference
from station import archive, decode

MODES = ("cpu", "dma", "ping")
PHASES = (3, 0, 27)  # ns. Coincident edges both sample the old state.
JOBS = 3


def digest(data):
    return sha256(data).hexdigest()


def samples(block):
    return [((i * 73 + (i // 4) ** 2 * 11 + 147 * block) % 937) - 468
            + (123 if i % 4 == block else -101) for i in range(1024)]


def payload(block):
    raw = samples(block)
    rows = []
    for i in range(1024):
        if i % 16 >= 12:
            window = [raw[i - 4*k] if i >= 4*k else 0 for k in range(16)]
            rows.append((i % 4, reference(window, TAPS)))
    stats = []
    for lane in range(4):
        v = [v for tag, v in rows if tag == lane]
        stats.append((lane, min(v), max(v), sum(v), sum(x*x for x in v)))
    return archive(rows, stats)


def code(copy):
    program, waits, pc = firmware(copy)
    if copy:
        waits.update({4*(1+2*k): 1 for k in range(144)})
    waits[pc] = 9
    return program, waits, pc


def binary(copy):
    program = code(copy)[0]
    return struct.pack(f"<{len(program)}I", *program)


def after(t, period, phase=0):
    return phase + period * ((t - phase) // period + 1)


def predict(mode, phase):
    copy = mode == "cpu"
    # Retirements minus the final write-back edge. 15 ALU, 17 bus ops,
    # optionally 144 LW/SW pairs, 16 two-cycle reads and a nine-cycle notice.
    waits = 16*2 + 9 + 144*copy
    response = 15*3 + (17 + 288*copy)*4 + waits - 1
    start, rows = 0, []
    for n in range(JOBS):
        ready = start + (1023*10 + 1 + 11 + 16)*10
        # DMA starts on next edge. First ack +2, last +288, release +296.
        request = ready if copy else ready + 297*10
        dispatch = after(request, 40, phase) + 2*40
        notice = dispatch + response*40
        reclaim = after(notice, 10) + 2*10
        rows.append(dict(start=start, ready=ready, request=request, dispatch=dispatch,
                         notice=notice, reclaim=reclaim, latency=notice-ready,
                         bank=(n % 2 if mode == "ping" else 0)))
        start = (ready if mode == "ping" else reclaim) + 10
    return dict(cpuCycles=response, waitCycles=waits, dmaCycles=0 if copy else 296, jobs=rows)


def forecast():
    raw = b"".join(struct.pack("<1024h", *samples(b)) for b in range(JOBS))
    return dict(case="EX-222-D2", unit="ns", periods=[10, 40], errorTolerance=0,
                maxLatency=15000, ranking=["ping", "dma", "cpu"],
                rule="All bytes and events exact, each notice <= 15 us after statistics. "
                     "Rank by third notice from first sample. Resolve a tie by LUT4 count. "
                     "Only routes meeting both clocks at seeds 1,2,3 qualify.",
                inputSha256=digest(raw), coefficients=list(TAPS),
                payloadSha256=[digest(payload(i)) for i in range(JOBS)],
                notices=[16 | decode(payload(i)) for i in range(JOBS)],
                programs={m: digest(binary(m == "cpu")) for m in MODES},
                expected={str(p): {m: predict(m, p) for m in MODES} for p in PHASES},
                faults=["DMA word 71: no dispatch", "failed notice: no release"])


if __name__ == "__main__":
    print(json.dumps(forecast(), indent=2))
