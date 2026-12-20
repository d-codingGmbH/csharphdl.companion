#!/usr/bin/env python3
"""PORT-A. Replay two sources sharing a memory port against hand-written schedules.

The key of a word is its source and sequence tag. Its fields are address and
value. Each offer time is the earliest edge at which that word is available.
A source holds its head until accepted and offers at most one word per edge.
The optional b- word was accepted before the observation window.
"""
from collections import Counter, deque
import json
from pathlib import Path
from typing import NamedTuple


class Word(NamedTuple):
    tag: str
    address: int
    value: int


class Edge(NamedTuple):
    selected: Word | None
    accepted: Word | None
    delivered: Word | None
    slot: Word | None


def load():
    data = json.loads(Path(__file__).with_name("port.json").read_text(encoding="utf-8"))
    return {key: Word(key, *fields) for key, fields in data["words"].items()}, data["cases"]


def trace(words, case, buffered):
    """Choose from pre-edge state. Update the slot only after observing delivery."""
    priority, held = "a", None
    head = {"a": 0, "b": 0}
    slot = words[case["initial"]] if buffered and "initial" in case else None
    rows = []
    for t, bit in enumerate(case["ready"]):
        if bit not in ("0", "1"):
            raise ValueError(f"edge {t}: ready must be binary")
        ready = bit == "1"
        offers = {s: words[f"{s}{head[s]}"] for s, release in case["offers"].items()
                  if head[s] < len(release) and release[head[s]] <= t}
        selected = held or offers.get(priority) or next(iter(offers.values()), None)
        accepted = selected if ready or (buffered and slot is None) else None
        delivered = (slot if buffered else selected) if ready else None
        if accepted:
            source = accepted.tag[0]
            head[source] += 1
            priority = "b" if source == "a" else "a"
            held = None
        else:
            held = selected
        if buffered and (accepted or delivered):
            slot = accepted
        rows.append(Edge(selected, accepted, delivered, slot))
    return rows


def monitor(words, case, buffered, rows):
    """Check card identities, service order and per-source balances at every edge."""
    pending = deque()
    balance = Counter()
    if buffered and "initial" in case:
        first = words[case["initial"]]
        pending.append(first)
        balance[first.tag[0]] += 1
    counts, passed = Counter(), Counter()
    held = None
    for t, (bit, row) in enumerate(zip(case["ready"], rows, strict=True)):
        if held and row.selected != held:
            raise ValueError(f"edge {t}: changed stalled selection")
        held = row.selected if row.accepted is None else None
        incoming, outgoing = row.accepted, row.delivered
        if incoming:
            if bit == "0" and (not buffered or pending):
                raise ValueError(f"edge {t}: accepted despite backpressure")
            source = incoming.tag[0]
            number = counts[source]
            releases = case["offers"][source]
            if (incoming != row.selected or number >= len(releases) or releases[number] > t
                    or incoming != words[f"{source}{number}"]):
                raise ValueError(f"edge {t}: invalid acceptance")
            # A continuously waiting source can be passed at most once.
            for s, times in case["offers"].items():
                if s == source:
                    passed[s] = 0
                elif counts[s] < len(times) and times[counts[s]] <= t:
                    passed[s] += 1
                    if passed[s] > 1:
                        raise ValueError(f"edge {t}: unfair service of {s}")
            counts[source] += 1
            balance[source] += 1
        if buffered:
            expected = pending.popleft() if pending and bit == "1" else None
            if incoming:
                pending.append(incoming)
        else:
            expected = incoming if bit == "1" else None
        if outgoing != expected:
            raise ValueError(f"edge {t}: delivery {outgoing}, expected {expected}")
        if outgoing:
            balance[outgoing.tag[0]] -= 1
        if len(pending) > 1 or row.slot != next(iter(pending), None):
            raise ValueError(f"edge {t}: slot mismatch")
        if balance != Counter([row.slot.tag[0]] if row.slot else []):
            raise ValueError(f"edge {t}: word balance mismatch")
    return balance


def tags(rows, field):
    return [word.tag if word else "-" for word in (getattr(row, field) for row in rows)]


def check(words, case, buffered):
    rows = trace(words, case, buffered)
    monitor(words, case, buffered, rows)
    if buffered:
        expected = case["buffered"]
    else:
        expected = {"in": case["direct"], "out": case["direct"],
                    "slot": "- " * len(rows)}
    for key, name in (("in", "accepted"), ("out", "delivered"), ("slot", "slot")):
        if tags(rows, name) != expected[key].split():
            raise ValueError(f"{name} differs from hand schedule: {tags(rows, name)}")
    return rows


def main():
    words, cases = load()
    schedules = 0
    for name, case in cases.items():
        for buffered in ([True] if "initial" in case else [False, True]):
            rows = check(words, case, buffered)
            schedules += 1
            if name == "six":
                kind = "buffered" if buffered else "direct"
                print(kind, " ".join(tags(rows, "delivered")))
    print(f"PASS PORT-A: {len(cases)} cases, {schedules} schedules")


if __name__ == "__main__":
    main()
