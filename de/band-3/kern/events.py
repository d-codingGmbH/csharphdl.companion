def events(data, program):
    writers, stores, result = {}, {}, []
    kinds = {"SB": "store", "LW": "load", "LBU": "load", "BEQ": "branch",
             "JAL": "branch", "LUI": "compute", "ADDI": "compute", "ANDI": "compute"}
    for index, row in enumerate(data["path"][:-1]):
        pc = row["pc"]
        if int(pc, 16) != index * 4 or program[index]["assembly"].split()[0] != row["op"]:
            raise ValueError(f"Unexpected execution path at {pc}")
        name = "pc" + pc
        kind = kinds[row["op"]]
        producers = [writers[r] for r in row["src"] if r != "x0"]
        event = dict(Cycle=index, TransactionId=name, Operation=kind, Producers=producers)
        if kind in ("store", "load"):
            address = int(row["address"], 16)
            event["Address"] = address
            event["ResponseCycles"] = data["rules"]["fixed"]["waits"] if pc == data["storePC"] else 0
            # This path only reads back one stored byte, at its exact byte address.
            if kind == "store":
                stores[address] = name
            elif address in stores:
                producers.append(stores[address])
        if kind == "branch":
            event["Taken"] = row["taken"]
        if row["dst"] not in (None, "x0"):
            writers[row["dst"]] = name
        result.append(event)
    if (len(result) != 11 or result[-1]["TransactionId"] != "pc28" or not result[-1]["Taken"]
            or result[8]["ResponseCycles"] != 2 or result[9]["Producers"] != ["pc04", "pc20"]
            or data["path"][-1]["op"] != "EBREAK"):
        raise ValueError("Unexpected EX-128 window, memory wait or dependency")
    return result
