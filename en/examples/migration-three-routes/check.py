#!/usr/bin/env python3
"""EX-089: fixed trace versus three host models, not real HDL or EDA."""

# Each row: reset, in_valid, in_data, out_ready, pre-edge ready,
# input transfer, output transfer, post-edge pending, data register.
# None = unknown/unobserved; the first reset establishes pending=0.
ROWS = (
    (1, 0, 0x00, 0, None, 0, 0, 0, 0xD7),
    (0, 1, 0x12, 0, 1, 1, 0, 1, 0xED),
    (0, 1, 0x34, 0, 0, 0, 0, 1, 0xED),
    (0, 1, 0x34, 1, 1, 1, 1, 1, 0xCB),
    (1, 1, 0xFF, 1, 1, 0, 0, 0, 0xCB),
    (0, 0, 0x00, 0, 1, 0, 0, 0, 0xCB),
    (0, 1, 0xA5, 1, 1, 1, 0, 1, 0x5A),
    (0, 0, 0x00, 1, 1, 0, 1, 0, 0x5A),
    (0, 0, 0x00, 0, 1, 0, 0, 0, 0x5A),
)


class Wrapped:
    # Imported combinational function wrapped by independently clocked buffer.
    def __init__(self):
        self.pending, self.data = None, 0xD7  # arbitrary test sentinel only
    def step(self, r, iv, x, ore):
        ready = None if self.pending is None else int(not self.pending or ore)
        ti = int(not r and iv and ready)
        to = int(not r and self.pending and ore)
        if r:
            self.pending = 0
        else:
            if ti:
                self.data = x ^ 0xFF
            self.pending = int(bool(ti or (self.pending and not to)))
        return ready, ti, to, self.pending, self.data


class Behavioral:
    # Explicit three-way queue update, unlike the wrapper's Boolean equation.
    def __init__(self):
        self.valid, self.register = None, 0xD7
    def step(self, r, iv, x, ore):
        ready = None if self.valid is None else int(self.valid == 0 or ore == 1)
        ti = 0 if r else int(iv == 1 and ready == 1)
        to = 0 if r else int(self.valid == 1 and ore == 1)
        if r:
            self.valid = 0
        elif ti:
            self.register = 255 - x
            self.valid = 1
        elif to:
            self.valid = 0
        return ready, ti, to, self.valid, self.register


class Structural:
    # Fictional bit cells, NOT an actual mapped netlist or technology model.
    def __init__(self):
        self.v = None
        self.bits = [(0xD7 >> i) & 1 for i in range(8)]
    def step(self, r, iv, x, ore):
        ready = None if self.v is None else (1 - self.v) | ore
        ti = 0 if r else iv & ready
        to = 0 if r else self.v & ore
        if r:
            next_v = 0
        else:
            next_v = ti | (self.v & (1 - to))
        self.bits = [((x >> i) & 1) ^ 1 if ti else self.bits[i] for i in range(8)]
        self.v = next_v
        return ready, ti, to, self.v, sum(b << i for i, b in enumerate(self.bits))


def main():
    models = [Wrapped(), Behavioral(), Structural()]
    output_words = []
    for index, row in enumerate(ROWS):
        r, iv, x, ore, *expected = row
        pre_data = models[0].data
        actual = [m.step(r, iv, x, ore) for m in models]
        for model, observation in zip(models, actual):
            assert observation == tuple(expected), (index, type(model).__name__, observation, expected)
        if expected[2]:
            output_words.append(pre_data)
    assert output_words == [0xED, 0x5A]
    # A faulty design that fails to suppress transfer at reset would count one
    # input and one output at edge 4, where the contract requires neither.
    reset_row = ROWS[4]
    assert reset_row[0] == 1 and reset_row[1] == reset_row[3] == 1
    assert reset_row[6:8] == (0, 0)
    faulty_input = reset_row[1] & reset_row[4]
    faulty_output = 1 & reset_row[3]  # pending was one before the edge
    assert (faulty_input, faulty_output) == (1, 1) != reset_row[6:8]
    print('PASS: 9-edge hand oracle, three host models, reset-transfer counterexample; outputs ED, 5A; no HDL/EDA executed')


if __name__ == '__main__':
    main()
