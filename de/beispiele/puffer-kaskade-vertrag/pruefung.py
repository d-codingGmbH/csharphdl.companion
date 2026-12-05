#!/usr/bin/env python3
"""Two independent one-entry teaching stages; no HDL or hardware execution."""
if not __debug__:
    raise SystemExit('Run without -O so host assertions remain active')

# reset, input_valid, input_data, output_ready
stimulus = [(1,0,0,0), (0,1,0x12,0), (0,1,0x34,0),
            (0,1,0x56,0), (0,1,0x56,1), (1,1,0x78,1),
            (0,1,0x9a,1), (0,0,0,1), (0,0,0,1)]
# ready-A, ready-B, input/middle/output transfers, next valid-A/B, next data-A/B, output
expected = [
    (1,1,0,0,0,0,0,0xaa,0xbb,None),
    (1,1,1,0,0,1,0,0xed,0xbb,None),
    (1,1,1,1,0,1,1,0xcb,0x12,None),
    (0,0,0,0,0,1,1,0xcb,0x12,None),
    (1,1,1,1,1,1,1,0xa9,0x34,0x12),
    (1,1,0,0,0,0,0,0xa9,0x34,None),
    (1,1,1,0,0,1,0,0x65,0x34,None),
    (1,1,0,1,0,0,1,0x65,0x9a,None),
    (1,1,0,0,1,0,0,0x65,0x9a,0x9a),
]


def advance(p0, d0, p1, d1, reset, valid, data, out_ready):
    ready1 = int(not p1 or out_ready)
    ready0 = int(not p0 or ready1)
    ti = int(not reset and valid and ready0)
    tm = int(not reset and p0 and ready1)
    to = int(not reset and p1 and out_ready)
    delivered = d1 if to else None
    if reset:
        return (ready0,ready1,ti,tm,to,0,0,d0,d1,delivered)
    n0 = int(bool(ti or (p0 and not tm)))
    n1 = int(bool(tm or (p1 and not to)))
    return (ready0,ready1,ti,tm,to,n0,n1,(data ^ 0xff) if ti else d0,
            (d0 ^ 0xff) if tm else d1,delivered)

p0, d0, p1, d1 = 0, 0xaa, 0, 0xbb  # arbitrary fixture, no startup claim
queue, outputs = [], []
for index, (row, exp) in enumerate(zip(stimulus, expected)):
    actual = advance(p0,d0,p1,d1,*row)
    assert actual == exp, (index, actual, exp)
    r0,r1,ti,tm,to,p0,p1,d0,d1,out = actual
    if row[0]:
        queue.clear()
    else:
        if to:
            assert queue and queue.pop(0) == out
            outputs.append(out)
        if ti:
            queue.append(row[2])  # two inversions preserve original byte
        assert len(queue) == p0 + p1
assert outputs == [0x12, 0x9a] and not queue
assert all(((x ^ 0xff) ^ 0xff) == x for x in range(256))
print('PASS: nine edge states, independent queue, reset cancellation, 256 double inversions')
print('Only ideal host models; no actual HDL, physical timing or target execution.')
