#!/usr/bin/env python3
"""Finite comparison of memory models on the host without HDL simulation, synthesis or hardware execution."""
from itertools import product


def specification(memory, output, reset, read, write, ra, wa, value):
    """Evaluate the interface contract using the values in the old state."""
    if reset:
        return memory, 0
    new_output = memory[ra] if read else output
    new_memory = tuple(value if write and i == wa else x
                       for i, x in enumerate(memory))
    return new_memory, new_output


def register_bank(memory, output, reset, read, write, ra, wa, value):
    cells = list(memory)
    if reset:
        return tuple(cells), 0
    selected = cells[ra] if read else output
    for index in range(len(cells)):
        if write and index == wa:
            cells[index] = value
    return tuple(cells), selected


def ram_primitive(memory, output, reset, read, write, ra, wa, value):
    """Model an array that selects the read word before the edge and registers it externally in Q."""
    words = list(memory)
    if reset:
        return tuple(words), 0
    previous_word = words[ra] if read else None
    if write:
        words[wa] = value
    return tuple(words), previous_word if read else output


def bad_write_first(memory, output, reset, read, write, ra, wa, value):
    words = list(memory)
    if reset:
        return tuple(words), 0
    if write:
        words[wa] = value
    return tuple(words), words[ra] if read else output


def bad_latency(memory, output, pending, reset, read, write, ra, wa, value):
    """Injected fault: the response passes through one extra pipeline register."""
    words = list(memory)
    if reset:
        return tuple(words), 0, None
    next_pending = words[ra] if read else None
    next_output = pending if pending is not None else output
    if write:
        words[wa] = value
    return tuple(words), next_output, next_pending


def request_ok(depth, reset, read, write, ra, wa):
    return reset or ((not read or 0 <= ra < depth)
                     and (not write or 0 <= wa < depth))


def main():
    total = 0
    for width, depth in ((1, 2), (1, 3), (2, 2)):
        values = range(1 << width)
        cases = 0
        address_values = range(1 << max(1, (depth - 1).bit_length()))
        for memory in product(values, repeat=depth):
            for output, reset, read, write, ra, wa, value in product(
                    values, range(2), range(2), range(2),
                    address_values, address_values, values):
                if not request_ok(depth, reset, read, write, ra, wa):
                    continue
                args = (memory, output, reset, read, write, ra, wa, value)
                expected = specification(*args)
                assert register_bank(*args) == expected, args
                assert ram_primitive(*args) == expected, args
                cases += 1
        print(f'W={width}, D={depth}: both models matched the specification on all {cases} transitions.')
        total += cases
    # The trace in the book uses 8-bit hexadecimal values. The initial contents
    # of words the trace never observes may be chosen arbitrarily.
    memory, output = (0, 0, 0, 0), 0xAA
    trace = (
        (1, 0, 0, 0, 0, 0x00, 0x00, 0x00),
        (0, 0, 1, 0, 1, 0x12, 0x00, 0x12),
        (0, 1, 1, 1, 1, 0x34, 0x12, 0x34),
        (0, 1, 0, 1, 0, 0x00, 0x34, 0x34),
        (0, 0, 0, 0, 0, 0x00, 0x34, 0x34),
        (1, 0, 1, 0, 1, 0x56, 0x00, 0x34),
    )
    for reset, read, write, ra, wa, value, expected_q, expected_word in trace:
        args = (memory, output, reset, read, write, ra, wa, value)
        expected = specification(*args)
        assert register_bank(*args) == expected
        assert ram_primitive(*args) == expected
        memory, output = expected
        assert (output, memory[1]) == (expected_q, expected_word)
    assert not request_ok(3, 0, 1, 0, 3, 0)
    assert not request_ok(3, 0, 0, 1, 0, 3)
    assert request_ok(3, 0, 0, 0, 3, 3)
    assert request_ok(3, 1, 1, 1, 3, 3)
    collision = ((0, 0), 0, 0, 1, 1, 0, 0, 1)
    assert specification(*collision)[1] == 0
    assert bad_write_first(*collision)[1] == 1
    latency = ((1, 0), 0, 0, 1, 0, 0, 0, 0)
    assert specification(*latency)[1] == 1
    first = bad_latency(latency[0], latency[1], None, *latency[2:])
    assert first[1:] == (0, 1)
    second = bad_latency(first[0], first[1], first[2], 0, 0, 0, 0, 0, 0)
    assert second[1:] == (1, None)
    print(f'Checked {total} transitions and 6 clock edges. Detected invalid addresses and 2 injected faults.')


if __name__ == '__main__':
    main()
