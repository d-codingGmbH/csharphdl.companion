"""EX-091: finite host traces only; no HDL or formal tool."""
INPUT = (0x12, 0x34, 0x56)
EXPECTED_OUTPUT = (0xED, 0xCB, 0xA9)
# Each row: offered, input_ready, output_valid, input accepted, output accepted.
# None denotes absence, never an HDL unknown. Output-ready is always 1.
EXPECTED_A = ((0x12, 1, 0, 0x12, None),
              (0x34, 1, 1, 0x34, 0xED),
              (0x56, 1, 1, 0x56, 0xCB),
              (None, 1, 1, None, 0xA9))
EXPECTED_B = ((0x12, 1, 0, 0x12, None),
              (0x34, 0, 0, None, None),
              (0x34, 1, 1, 0x34, 0xED),
              (0x56, 0, 0, None, None),
              (0x56, 1, 1, 0x56, 0xCB),
              (None, 0, 0, None, None),
              (None, 1, 1, None, 0xA9))

def run(delay, lose_second=False):
    # pending is (data, age), initially empty by explicit assumption.
    pending, next_index, delivered, rows = None, 0, [], []
    for _edge in range(20):
        offered = INPUT[next_index] if next_index < len(INPUT) else None
        out_valid = pending is not None and pending[1] >= delay - 1
        ready = pending is None or out_valid  # out_ready is constantly one
        accepted = offered if offered is not None and ready else None
        output = pending[0] if out_valid else None
        rows.append((offered, int(ready), int(out_valid), accepted, output))
        if output is not None:
            delivered.append(output)
            pending = None
        elif pending is not None:
            pending = (pending[0], pending[1] + 1)
        if accepted is not None:
            # Fault injection violates the output-delivery contract, but input
            # acceptance still occurs and the source advances normally.
            dropped = lose_second and next_index == 1
            next_index += 1
            if not dropped:
                pending = (accepted ^ 0xFF, 0)
        if next_index == len(INPUT) and pending is None:
            return tuple(rows), tuple(delivered)
    raise AssertionError('bounded drain failed')

rows_a, output_a = run(1)
rows_b, output_b = run(2)
assert rows_a == EXPECTED_A and rows_b == EXPECTED_B
assert output_a == output_b == EXPECTED_OUTPUT
assert rows_a != rows_b
fault_rows, fault_output = run(2, lose_second=True)
assert fault_output == (0xED, 0xA9) and fault_output != EXPECTED_OUTPUT
assert tuple(row[3] for row in fault_rows if row[3] is not None) == INPUT
print('EX-091: expected A and B traces match; same three output transactions, distinct cycles.')
print('Lost accepted second word detected: ED, A9 instead of ED, CB, A9.')
print('Host trace only; no HDL co-simulation or formal proof.')
