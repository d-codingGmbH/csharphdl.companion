#!/usr/bin/env python3
"""EX-101: finite two-slot teaching model and manually specified expectations."""
if not __debug__:
    raise SystemExit('Run without -O: checks require assertions.')

# reset, input-valid, input-data, output-ready; stable pre-edge observations.
EVENTS = [(1,1,0x10,1),(0,1,0x12,0),(0,1,0x34,0),(0,1,0x56,0),
          (0,1,0x56,0),(0,1,0x56,1),(0,1,0x78,1),(0,1,0x9A,0),
          (0,1,0x9A,1),(0,1,0xA5,1),(0,0,0x00,0),(1,1,0xC3,1),
          (0,1,0x00,1),(0,1,0xFF,0),(0,1,0x42,1),(0,0,0x00,1),
          (0,0,0x00,1),(0,0,0x00,1)]
# pre input-ready, pre output-valid/data, input/output transfers, post FIFO.
EXPECTED = [(1,0,None,0,0,()),(1,0,None,1,0,(0xED,)),
            (1,1,0xED,1,0,(0xED,0xCB)),(0,1,0xED,0,0,(0xED,0xCB)),
            (0,1,0xED,0,0,(0xED,0xCB)),(1,1,0xED,1,1,(0xCB,0xA9)),
            (1,1,0xCB,1,1,(0xA9,0x87)),(0,1,0xA9,0,0,(0xA9,0x87)),
            (1,1,0xA9,1,1,(0x87,0x65)),(1,1,0x87,1,1,(0x65,0x5A)),
            (0,1,0x65,0,0,(0x65,0x5A)),(1,1,0x65,0,0,()),
            (1,0,None,1,0,(0xFF,)),(1,1,0xFF,1,0,(0xFF,0x00)),
            (1,1,0xFF,1,1,(0x00,0xBD)),(1,1,0x00,0,1,(0xBD,)),
            (1,1,0xBD,0,1,()),(1,0,None,0,0,())]


def run(defect=False):
    cells, read, write, count = [None, None], 0, 0, 0
    expected_queue, trace, inputs, outputs, aborted, issues = [], [], [], [], [], []
    held_offer = None
    for edge, (reset, valid, offered, ready_out) in enumerate(EVENTS):
        if not reset and held_offer is not None:
            assert valid and offered == held_offer, f'offer changed during stall at {edge}'
        ready_in = int(count < 2 or ready_out)
        valid_out = int(count > 0)
        head = cells[read] if valid_out else None
        take_in = int(not reset and valid and ready_in)
        take_out = int(not reset and valid_out and ready_out)
        pre_count = count
        if reset:
            aborted.extend(expected_queue)
            expected_queue.clear()
            count, read, write = 0, 0, 0
        else:
            if take_out:
                outputs.append(head)
                if not expected_queue:
                    issues.append((edge, 'unexpected output'))
                else:
                    expected_head = expected_queue.pop(0)
                    if head != expected_head:
                        issues.append((edge, 'wrong order/value', head, expected_head))
                read, count = (read + 1) % 2, count - 1
            if take_in:
                inputs.append(offered)
                expected_queue.append(offered ^ 0xFF)
                # Fault writes into the new head, destroying an older pending word.
                position = read if defect and pre_count == 2 and take_out else write
                cells[position] = offered ^ 0xFF
                write, count = (write + 1) % 2, count + 1
        post = tuple(cells[(read + i) % 2] for i in range(count))
        if list(post) != expected_queue:
            issues.append((edge, 'queue mismatch', post, tuple(expected_queue)))
        held_offer = offered if not reset and valid and not ready_in else None
        trace.append((ready_in, valid_out, head, take_in, take_out, post))
    return trace, inputs, outputs, aborted, issues


def main():
    trace, inputs, outputs, aborted, issues = run()
    assert trace == EXPECTED and not issues
    assert inputs == [0x12,0x34,0x56,0x78,0x9A,0xA5,0x00,0xFF,0x42]
    assert outputs == [0xED,0xCB,0xA9,0x87,0xFF,0x00,0xBD]
    assert aborted == [0x65,0x5A]
    bad, _, _, _, violations = run(defect=True)
    assert bad[5] != EXPECTED[5] and violations and violations[0][0] == 5
    print('PASS: 18 predetermined edge states; 9 accepted, 7 delivered, 2 reset-canceled')
    print('Detected full-exchange ordering defect at edge 5:', violations[0])
    print('Finite digital host model only; no actual HDL, EDA, analog or CDC run')


if __name__ == '__main__':
    main()
