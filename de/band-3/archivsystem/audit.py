"""Replay stored measurements without an installed SDK, simulator or FPGA."""
from collections import defaultdict
import json
from pathlib import Path
import struct
import gzip

from forecast import HERE, MODES, PHASES, JOBS, forecast, digest, payload
from trials import trials


def same(label, actual, expected):
    if actual != expected:
        if isinstance(actual,list) and isinstance(expected,list):
            for i,(a,b) in enumerate(zip(actual,expected)):
                if a != b:
                    raise ValueError(f"{label} at {i}: observed {str(a)[:80]}, expected {str(b)[:80]}")
            raise ValueError(f"{label} length {len(actual)} != {len(expected)}")
        raise ValueError(f"{label}: observed {str(actual)[:64]}, expected {str(expected)[:64]}")


def check_run(mode, phase, fault, raw, native, replay, plan):
    rows = defaultdict(list)
    for line in raw.splitlines():
        key,*data = line.split()
        if key.startswith("bench.sv:"):
            continue
        rows[key].append(data)
    if fault:
        same("failed component", rows["FAULT"], [["DMA" if fault==1 else "CPU"]])
        same("failed transfer", rows["FREE"] + rows["NOTICE"], [])
        if fault == 1:
            same("no dispatch", rows["GO"]+rows["REQ"], [])
            same("stopped before word 71", [int(r[1]) for r in rows["W"]], list(range(71)))
        else:
            same("failed notice address", rows["BUS"][-1][3], "10000700")
            same("single dispatch", len(rows["GO"]), 1)
        return
    same("fault", rows["FAULT"], [])
    exp = plan["expected"][str(phase)][mode]
    jobs = exp["jobs"]
    for key, name in zip(("START","READY","REQ","GO","NOTICE","FREE"),
                         ("start","ready","request","dispatch","notice","reclaim"), strict=True):
        same(key, [int(r[0]) for r in rows[key]], [j[name] for j in jobs])
    same("bank", [int(r[1]) for r in rows["START"]], [j["bank"] for j in jobs])
    same("published", [int(r[1],16) for r in rows["NOTICE"]], plan["notices"])
    copy = mode == "cpu"
    trace = replay["software" if copy else "assisted"]
    same("last SDK store", trace["stores"][-1], exp["cpuCycles"])
    same("FIR count",len(rows["Y"]),1024*JOBS)
    same("all words",len(rows["RAM"]),144*JOBS)
    same("DMA starts", rows["DMA"], [] if copy else [
        [str(j["ready"]+10),str(j["bank"])] for j in jobs])
    expected_w, expected_ret, expected_bus, expected_wait = [],[],[],[]
    for b,job in enumerate(jobs):
        out = rows["Y"][1024*b:1024*(b+1)]
        same("filter times", [int(t) for t,_ in out], [job["start"]+120+100*i for i in range(1024)])
        same("native FIR", digest(struct.pack("<1024h",*(int(v) for _,v in out))),native[b]["filter"])
        data = payload(b)
        words = struct.unpack("<144I", data)
        same("RAM",rows["RAM"][144*b:144*(b+1)],[[str(k),f"{v:08x}"] for k,v in enumerate(words)])
        if not copy:
            expected_w.extend([[str(job["ready"]+10+10*t),str(k),f"{v:08x}"]
                               for t,k,v in native[b]["transfer"]["writes"]])
        c = native[b]["cpu" if copy else "dma"]
        same("CPU retirements", c["retire"], trace["retirements"])
        same("CPU store edges", [t for t,pc,w,a in c["bus"] if w], trace["stores"])
        same("native wait count", c["waits"], exp["waitCycles"])
        start = job["dispatch"]
        expected_ret.extend([[str(start+40*t),f"{4*i:08x}"] for i,t in enumerate(c["retire"])])
        for t,pc,w,a in c["bus"]:
            elapsed = start+40*t
            notice = a == 0x10000700
            value = plan["notices"][b] if notice else words[(a & 1023)//4]
            expected_bus.append([str(elapsed),f"{pc:08x}",str(w),f"{a:08x}",f"{value:08x}"])
            delay = 9 if notice else 0 if w else 1 if a<0x10000400 else 2
            expected_wait.extend([[str(elapsed-40*k),f"{a:08x}"] for k in range(delay,0,-1)])
    for key, expected in (("W",expected_w), ("BUS",expected_bus), ("RET",expected_ret),
                           ("WAIT",expected_wait)):
        same(key,rows[key],expected)
    end = int(rows["NOTICE"][-1][0])
    return dict(endNs=end, payloadMBps=round(1728000/end,4),
                latenciesNs=[j["latency"] for j in jobs], passed=max(j["latency"] for j in jobs)<=15000,
                instructions=len(rows["RET"]), transfers=len(rows["BUS"]), waits=len(rows["WAIT"]))


def evaluate(raw):
    plan = json.loads((HERE / "forecast.json").read_bytes())
    same("forecast",forecast(),plan)
    results = {str(p):{} for p in PHASES}
    for mode,p,fault in trials():
        trace = raw["traces"][f"{mode}.{p}.{fault}"]
        result = check_run(mode,p,fault,trace,raw["native"],raw["replay"],plan)
        if not fault:
            results[str(p)][mode] = result
    for matrix in results.values():
        same("ranking",sorted(matrix,key=lambda m:matrix[m]["endNs"]),plan["ranking"])
    return results


def frequencies(report):
    clocks = report["fmax"]
    same("clock count",len(clocks),2)
    result = []
    for name,target in (("Fast",100),("Slow",25)):
        value = clocks[f"$glbnet${name}$TRELLIS_IO_IN"]
        same("requested clock",value["constraint"],target)
        result.append(value["achieved"])
    return result


def summarize(raw):
    simulations = evaluate(raw)
    routes = {}
    for mode in MODES:
        mapped = raw["mapped"][mode]["cells"]
        same("mapped crossings",raw["mapped"][mode]["domains"]["crossings"],
             [["ak1_TRELLIS_FF_Q","DI","Slow","Fast"],["rq1_TRELLIS_FF_Q","DI","Fast","Slow"]])
        for grade in (6,8):
            cells, mhz = [], []
            prefix = "" if grade==6 else "g8."
            for seed in range(1,4):
                data = raw["reports"][f"{prefix}{mode}.{seed}"]
                report = data["timing"]
                cdc = data["cdc"]
                mhz.append(frequencies(report))
                cells.append({k:v["used"] for k,v in report["utilization"].items()
                              if k in ["DP16KD","TRELLIS_FF","MULT18X18D","TRELLIS_COMB","TRELLIS_IO"]})
                same("dual-port",cdc["dualClockBlock"],"source.0.0" if mode=="cpu" else "target.0.0")
                chains = cdc["chains"]
                same("directions",[c["direction"] for c in chains],["Fast-Slow","Slow-Fast"])
                paths = [p for p in report["critical_paths"] if p["from"]!=p["to"] and
                         "posedge" in p["from"] and "posedge" in p["to"]]
                same("crossings",len(paths),2)
                for chain in chains:
                    u,v,w = chain["pins"]
                    sender, receiver = chain["direction"].split("-")
                    same("domains",[u["CLK"],v["CLK"],w["CLK"]],
                         [cdc["clocks"][k] for k in (sender,receiver,receiver)])
                    same("stage 1",u["Q"],v["M"])
                    same("stage 2",v["Q"],w["M"])
                    same("fanout",chain["firstFanout"],[[chain["cells"][2],"M"]])
                    a,b = chain["cells"][:2]
                    if not any((p["path"][0]["from"]["cell"],p["path"][-1]["to"]["cell"]) == (a,b)
                               for p in paths):
                        raise ValueError(f"{mode} {grade} {seed} {a} -> {b}")
                    if len(set(chain["sites"]))!=3:
                        raise ValueError("unplaced synchronizer")
            same("seed resource counts",cells,[cells[0]]*3)
            routes[f"{mode}-{grade}"] = dict(LUT4=mapped["LUT4"],**cells[0],
                MHz=[[round(a,4),round(b,4)] for a,b in mhz],
                clocksMet=all(a>=100 and b>=25 for a,b in mhz))
    return dict(case="EX-222-D2",times=simulations,routes=routes,
                originalMHz=frequencies(raw["initial"]))


def check():
    record=json.loads((HERE/"results.json").read_bytes())
    for name,key in record.pop("hashes").items():
        same(name,digest((HERE/name).read_bytes()),key)
    record.pop("tools")
    with gzip.open(HERE/"measurements.json.gz") as f:
        raw=json.load(f)
    same("summary",summarize(raw),record)
    print("EX-222-D2 verified. 27 blocks, 5 fault injections, 18 system routes.")


if __name__ == "__main__":
    check()
