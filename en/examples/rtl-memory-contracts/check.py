#!/usr/bin/env python3
"""EX-050: compare host RAM models; no HDL/pseudocode execution."""
from itertools import product


def reference(mode, memory, output, valid, reset, re, ra, we, wa, data):
    # Read from pre-edge snapshot; independently form the post-write snapshot.
    before = tuple(memory)
    after = tuple(data if not reset and we and wa == i else x
                  for i, x in enumerate(before))
    valid_after = bool(not reset and re and ra < len(before))
    output_after = output
    if valid_after:
        output_after = after[ra] if mode == 'write-first' else before[ra]
    return after, output_after, valid_after


def branch_model(mode, memory, output, valid, reset, re, ra, we, wa, data):
    mem = list(memory)
    if reset:
        return tuple(mem), output, False
    write_ok = bool(we and wa < 3)
    if re and ra < 3:
        if mode == 'write-first' and write_ok and ra == wa:
            output = data
        else:
            output = mem[ra]
        valid = True
    else:
        valid = False
    if write_ok:
        mem[wa] = data
    return tuple(mem), output, valid


def step(mode, state, reset, re, ra, we, wa, data):
    return branch_model(mode, *state, reset, re, ra, we, wa, data)


def main():
    cases = 0
    for mode, mem, ra, wa, re, we, reset, data, valid in product(
        ('read-first', 'write-first'), product((0x12, 0xA5), repeat=3),
        range(4), range(4), (0, 1), (0, 1), (0, 1), (0x34, 0xA5), (0, 1)
    ):
        args = (mode, mem, 0xC3, valid, reset, re, ra, we, wa, data)
        expected = reference(*args)
        actual = branch_model(*args)
        assert expected == actual, (args, expected, actual)
        cases += 1
    # Reset and disabled reads invalidate output while retaining its data.
    initial = ((0x12, 0x34, 0x56), 0x00, False)
    inputs = [(0,1,0,0,0,0), (0,1,1,1,1,0xA5),
              (0,1,1,0,0,0), (0,1,2,1,0,0xC3),
              (0,1,3,1,2,0xEE), (0,1,2,1,3,0),
              (1,1,0,1,0,0), (0,1,0,0,0,0),
              (0,0,0,1,1,0x77)]
    expected_rf = [(0x12,1), (0x34,1), (0xA5,1), (0x56,1), (0x56,0),
                   (0xEE,1), (0xEE,0), (0xC3,1), (0xC3,0)]
    expected_wf = expected_rf.copy()
    expected_wf[1] = (0xA5, 1)
    for mode, expected_trace in [('read-first', expected_rf), ('write-first', expected_wf)]:
        state = initial
        for edge, (args, exp) in enumerate(zip(inputs, expected_trace, strict=True), 1):
            state = step(mode, state, *args)
            assert (state[1], state[2]) == exp, (mode, edge, state, exp)
        assert state[0] == (0xC3, 0x77, 0xEE)
    # Explicit distinguishing witnesses: wrong collision mode and reject-both fault.
    collision = step('read-first', initial, 0, 1, 1, 1, 1, 0xA5)
    wrong_mode = step('write-first', initial, 0, 1, 1, 1, 1, 0xA5)
    assert collision[1] == 0x34 and wrong_mode[1] == 0xA5
    invalid_read = step('read-first', initial, 0, 1, 3, 1, 2, 0xEE)
    assert invalid_read == ((0x12, 0x34, 0xEE), 0, False)
    reject_both_fault = initial[0]
    assert reject_both_fault != invalid_read[0]
    print(f'EX-050: {cases} host cases, two 9-edge traces, two fault witnesses passed')
    print('Scope: Python models only; no HDL, RAM primitive, synthesis or hardware execution.')


if __name__ == '__main__':
    main()
