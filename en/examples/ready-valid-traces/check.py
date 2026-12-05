#!/usr/bin/env python3
"""Finite LP-01 teaching trace with independently predetermined observations."""
if not __debug__:
    raise SystemExit('This assert-based check must not run with python -O.')

# (reset, input valid, input data, output ready), all sampled before the edge.
# 78 is offered and held while stalled, then abandoned by coordinated reset.
STIMULUS = [(1, 1, 0x7E, 1), (0, 1, 0x12, 0), (0, 1, 0x34, 0),
            (0, 1, 0x34, 0), (0, 1, 0x34, 1), (0, 1, 0x56, 1),
            (0, 1, 0x78, 0), (1, 1, 0x78, 1), (0, 1, 0x9A, 1),
            (0, 0, 0x00, 1), (0, 0, 0x00, 1)]
# (pre-pending, pre-data, input-ready, input-transfer, output-transfer,
#  post-pending, post-data). pre-data without pending is merely held bits.
EXPECTED = [(0, 0xD0, 1, 0, 0, 0, 0xD0), (0, 0xD0, 1, 1, 0, 1, 0xED),
            (1, 0xED, 0, 0, 0, 1, 0xED), (1, 0xED, 0, 0, 0, 1, 0xED),
            (1, 0xED, 1, 1, 1, 1, 0xCB), (1, 0xCB, 1, 1, 1, 1, 0xA9),
            (1, 0xA9, 0, 0, 0, 1, 0xA9), (1, 0xA9, 1, 0, 0, 0, 0xA9),
            (0, 0xA9, 1, 1, 0, 1, 0x65), (1, 0x65, 1, 0, 1, 0, 0x65),
            (0, 0x65, 1, 0, 0, 0, 0x65)]


def run(drop_exchange=False):
    pending, data = 0, 0xD0  # fixture, not power-on guarantee
    output, aborted, expected_queue, trace, errors = [], [], [], [], []
    stall_offer = None
    for edge, (reset, valid, offered, ready_out) in enumerate(STIMULUS):
        if not reset and stall_offer is not None:
            assert valid and offered == stall_offer, f'input changed while stalled at {edge}'
        ready_in = int(not pending or ready_out)
        take_in = int(not reset and valid and ready_in)
        take_out = int(not reset and pending and ready_out)
        pre_pending, pre_data = pending, data
        if reset:
            aborted.extend(expected_queue)
            expected_queue.clear()
            pending = 0
        else:
            if take_out:
                actual = data
                output.append(actual)
                if not expected_queue:
                    errors.append((edge, 'unexpected output', actual))
                else:
                    expected = expected_queue.pop(0)
                    if actual != expected:
                        errors.append((edge, 'wrong output', actual, expected))
            if take_in:
                expected_queue.append(offered ^ 0xFF)
            # Intentional bad priority drops a simultaneously accepted input.
            if drop_exchange and take_out:
                pending = 0
            elif take_in:
                data, pending = offered ^ 0xFF, 1
            elif take_out:
                pending = 0
        if len(expected_queue) != pending:
            errors.append((edge, 'queued words disagree with pending', len(expected_queue), pending))
        stall_offer = offered if not reset and valid and not ready_in else None
        trace.append((pre_pending, pre_data, ready_in, take_in, take_out, pending, data))
    if expected_queue:
        errors.append(('end', 'undelivered', tuple(expected_queue)))
    return trace, output, aborted, errors


def main():
    trace, output, aborted, errors = run()
    assert trace == EXPECTED, 'edge trace differs from independently written table'
    assert output == [0xED, 0xCB, 0x65] and aborted == [0xA9] and not errors
    bad, bad_output, _, bad_errors = run(drop_exchange=True)
    assert bad != EXPECTED and bad_errors and bad_output != output
    print('PASS: 11 ideal edge states; delivered ED CB 65; reset aborts A9')
    print('Detected exchange-priority defect:', bad_errors)
    print('Finite host test only: no HDL, physical timing, or target claim')


if __name__ == '__main__':
    main()
