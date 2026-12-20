"""EX-221/222. Compare the original CPU bus traces and DMA service times."""
from hashlib import sha256
import json
from pathlib import Path
import station

START = 14


def elapsed(cpu, dma, dispatch=START):
    if cpu["publications"] != 1 or cpu["trap"] != "breakpoint":
        raise ValueError("unpublished archive")
    # Origin: statistics ready. End: successful, acknowledged report store.
    ns = 10 * dma + 40 * (dispatch + cpu["response"])
    return dict(ns=ns, marginNs=15000 - ns, payloadMBps=round(576000 / ns, 3))


def validate(report):
    native = report["cpu"]
    dma = report["dma"]
    expected = next(station.frames(1))
    identity = sha256(expected).hexdigest()
    if (report["filter"]["blockSha256"] != identity or report["targetSha256"] != identity
            or dma["cycles"] != 368 or dma["writes"] != 144 or report["dispatch"] != START):
        raise ValueError("incomplete or different job")
    if (dma["releases"] != 1 or dma["blockSha256"] != identity or
            (dma["firstWrite"], dma["lastWrite"]) != (13, 360) or
            [(f["index"], f["writes"], f["releases"]) for f in dma["faults"]] !=
            [(0, 0, 0), (71, 71, 0), (143, 143, 0)]):
        raise ValueError("unverified DMA handoff")
    for mode in ("software", "assisted", "held", "failed"):
        row = native[mode]
        copy = mode == "software"
        ok = mode != "failed"
        wait = 34 + 5 * (mode == "held")
        if (row["targetSha256"] != identity or row["waits"] != wait or
                row["reads"] != 16 + 144 * copy or row["writes"] != ok + 144 * copy or
                row["instructions"] != 31 + ok + 288 * copy or
                row["response"] != 3 * 15 + 4 * (17 + 288 * copy) + wait - 1 or
                row["publications"] != int(ok) or
                row["message"] != ((16 | station.decode(expected)) if ok else None) or
                row["trap"] != ("breakpoint" if ok else "store-access-fault")):
            raise ValueError(mode)
    for mode in ("software", "assisted", "held"):
        if report["time"][mode] != elapsed(native[mode], 0 if mode == "software" else dma["cycles"]):
            raise ValueError("wrong endpoint")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    report = json.loads((here / "archive.json").read_bytes())
    validate(report)
    for mode in ("software", "assisted", "held", "failed"):
        raw = (here / "traces" / (mode + ".json")).read_bytes()
        cpu = report["cpu"][mode]
        if sha256(raw).hexdigest() != cpu["traceSha256"]:
            raise ValueError(mode)
        if sum(not row["ready"] for row in json.loads(raw)) != cpu["waits"]:
            raise ValueError("wait cycles")
        print(mode, cpu["trap"], report["time"].get(mode, "no publication"))
