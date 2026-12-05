"""A producer schedule and an independent two-entry queue model."""

from collections import deque


def stimuli(seed=8705):
    controls = [(1, 0, 0), (0, 1, 0), (0, 1, 0), (0, 1, 0),
                (0, 1, 1), (0, 0, 1), (0, 0, 1), (0, 0, None)]
    rows = []
    state = seed
    for reset, valid, ready in controls:
        state ^= (state << 13) & 0xffffffff
        state ^= state >> 17
        state ^= (state << 5) & 0xffffffff
        data = (state >> 8) & 255
        if len(rows) == 4:
            data = rows[-1]["InData"]  # Keep the offer until the receiver accepts it.
        if ready is None:
            ready = (state >> 1) & 1
        rows.append(dict(Reset=reset, InValid=valid, OutReady=ready, InData=data))
    return rows


def expected(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 8:
        raise ValueError("A case needs one to eight edges")
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"Reset", "InValid", "OutReady", "InData"}:
            raise ValueError("Missing or unexpected stimulus port")
        for key, value in row.items():
            limit = 255 if key == "InData" else 1
            if type(value) is not int or not 0 <= value <= limit:
                raise ValueError(f"{key} must be an unsigned integer from 0 to {limit}")
    if not rows[0]["Reset"]:
        raise ValueError("A replay must begin with reset")
    queue = deque()
    waiting = None
    samples = []
    for edge, row in enumerate(rows):
        rise = 10 + 20 * edge
        reset, valid, ready, data = (row[k] for k in ("Reset", "InValid", "OutReady", "InData"))

        def ports():
            result = dict(InReady=int(not reset and (len(queue) < 2 or ready)),
                          OutValid=int(not reset and bool(queue)))
            if result["OutValid"]:
                result["OutData"] = queue[0]
            return result

        if waiting is not None and not reset and (not valid or data != waiting):
            raise ValueError("Producer changed its unaccepted offer")
        pre = ports()
        samples.append((edge, rise, "PreCommit", pre))
        if reset:
            queue.clear()
        else:
            if pre["OutValid"] and ready:
                queue.popleft()
            if pre["InReady"] and valid:
                queue.append(data)
        waiting = data if valid and not reset and not pre["InReady"] else None
        samples.append((edge, rise, "Settled", ports()))
    return samples
