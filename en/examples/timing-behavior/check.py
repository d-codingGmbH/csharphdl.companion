#!/usr/bin/env python3
"""EX-037: discrete host trace checks, not an HDL or physical timing run."""


def counter(q, reset, enable):
    return 0 if reset else ((q + 1) % 6 if enable else q)


def buffer_step(valid, data, in_valid, in_data, out_ready):
    in_ready = not valid or out_ready
    before = data if valid else None
    if in_ready:
        return in_ready, before, bool(in_valid), in_data if in_valid else data
    return in_ready, before, valid, data


def main():
    trace = [(1, 1, 0), (0, 1, 1), (0, 1, 2), (0, 0, 2),
             (0, 1, 3), (1, 1, 0), (0, 1, 1)]
    q = 4
    for reset, enable, expected in trace:
        q = counter(q, reset, enable)
        if q != expected:
            raise AssertionError(('counter', expected, q))
    # in_valid, in_data, out_ready, expected ready, old offer, new valid/data
    cases = [(1, 'A', 0, 1, None, 1, 'A'), (1, 'B', 0, 0, 'A', 1, 'A'),
             (1, 'B', 1, 1, 'A', 1, 'B'), (0, None, 0, 0, 'B', 1, 'B'),
             (0, None, 1, 1, 'B', 0, None)]
    valid, data = False, None
    for in_valid, in_data, out_ready, ready, offer, next_valid, next_data in cases:
        actual_ready, actual_offer, valid, data = buffer_step(valid, data, in_valid, in_data, out_ready)
        if (actual_ready, actual_offer, valid) != (bool(ready), offer, bool(next_valid)):
            raise AssertionError(('buffer control', actual_ready, actual_offer, valid))
        if valid and data != next_data:
            raise AssertionError(('valid data', data, next_data))
    print('PASS: seven counter edges and five buffer edges in separate host models; no HDL or physical timing run.')


if __name__ == '__main__':
    main()
