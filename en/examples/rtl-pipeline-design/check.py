#!/usr/bin/env python3
"""Check a separate host model against a transaction queue, not HDL execution."""
from collections import deque
from random import Random

class Pipeline:
    def __init__(self, faulty=False):
        self.v0 = self.v1 = False
        self.product = self.addend = self.result = 0
        self.faulty = faulty

    def edge(self, valid, a, b, c, ready, reset):
        out_valid, out_data = self.v1, self.result
        advance = not self.v1 or ready
        in_transfer = not reset and valid and advance
        out_transfer = not reset and out_valid and ready
        if reset:
            self.v0 = self.v1 = False
        elif advance:
            # The faulty version shifts the current input addend alongside an
            # older product. This deliberately misaligns two transactions.
            next_result = self.product + (c if self.faulty else self.addend)
            next_v1 = self.v0
            if valid:
                self.product, self.addend = a * b, c
            if self.v0:
                self.result = next_result
            self.v0, self.v1 = valid, next_v1
        return in_transfer, out_transfer, out_valid, out_data, advance

def check(faulty=False):
    rng = Random(47047)
    dut = Pipeline(faulty)
    expected = deque()
    inputs = [(True, 3, 4, 5, True, False),
              (True, 7, 8, 9, True, False),
              (True, 2, 3, 4, False, False),
              (True, 2, 3, 4, True, False),
              (False, 0, 0, 0, True, False),
              (False, 0, 0, 0, True, False),
              (True, 255, 255, 255, True, False),
              (False, 0, 0, 0, True, False),
              (False, 0, 0, 0, True, True)]
    transfers = resets = stalls = 0
    held = None
    for n in range(4009):
        if n < len(inputs):
            valid, a, b, c, ready, reset = inputs[n]
        else:
            reset = rng.randrange(47) == 0
            ready = rng.randrange(4) != 0
            if held is None:
                valid = rng.randrange(4) != 0
                a, b, c = (rng.randrange(256) for _ in range(3))
            else:
                valid, a, b, c = True, *held
        old_valid, old_data = dut.v1, dut.result
        accepted, retired, out_valid, out_data, advance = dut.edge(valid, a, b, c, ready, reset)
        if reset:
            expected.clear()
            resets += 1
        else:
            if out_valid:
                assert expected, f"cycle {n}: unexpected output"
                assert out_data == expected[0], f"cycle {n}: got {out_data}, expected {expected[0]}"
            if retired:
                expected.popleft()
                transfers += 1
            if accepted:
                # Reference is a transaction-level mathematical calculation,
                # independent of stage registers and implementation order.
                expected.append(a * b + c)
            if not advance:
                stalls += 1
                assert dut.v1 == old_valid and dut.result == old_data
            assert len(expected) == int(dut.v0) + int(dut.v1)
        held = (a, b, c) if valid and not advance and not reset else None
    return transfers, resets, stalls

if __name__ == '__main__':
    result = check()
    try:
        check(faulty=True)
    except AssertionError as err:
        if str(err) != 'cycle 2: got 21, expected 17':
            raise AssertionError('unexpected failure in injected-fault run') from err
        print('PASS: deliberately misaligned operand detected:', err)
    else:
        raise SystemExit('FAIL: injected misalignment escaped the oracle')
    print(f'PASS: 4009 host cycles; output transfers={result[0]}, resets={result[1]}, stalls={result[2]}; no HDL execution')
