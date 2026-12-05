"""EX-083: Pure host trace, not an HDL or co-simulation engine."""
from dataclasses import dataclass

@dataclass(frozen=True)
class State:
    pending: int
    data: int

# reset, input valid, input data, output ready; rising-edge input profile.
STIMULUS = [(1, 1, 0x80, 1), (0, 1, 0x12, 0),
            (0, 1, 0x34, 0), (0, 1, 0x34, 0),
            (0, 1, 0x34, 1), (0, 0, 0x00, 1)]
# Manually derived: pre ready, pre valid, accepted input, delivered output,
# post valid, post data register. None denotes no transfer, not an X value.
EXPECTED = [(1, 1, None, None, 0, 0xA5),
            (1, 0, 0x12, None, 1, 0xED),
            (0, 1, None, None, 1, 0xED),
            (0, 1, None, None, 1, 0xED),
            (1, 1, 0x34, 0xED, 1, 0xCB),
            (1, 1, None, 0xCB, 0, 0xCB)]

def step(state, inputs, broken_reset=False):
    reset, iv, data, ready = inputs
    in_ready = int(not state.pending or ready)
    out_valid = state.pending
    # Events are defined at the edge by settled *pre-edge* values.
    gate = not reset or broken_reset
    take_in = bool(gate and iv and in_ready)
    take_out = bool(gate and out_valid and ready)
    accepted = data if take_in else None
    delivered = state.data if take_out else None
    early = (state.pending, state.data)  # edge before state updates propagate
    if reset:
        next_state = State(0, state.data)
    elif take_in:
        next_state = State(1, data ^ 0xFF)
    elif take_out:
        next_state = State(0, state.data)
    else:
        next_state = state
    actual = (in_ready, out_valid, accepted, delivered,
              next_state.pending, next_state.data)
    return next_state, actual, early

def run(broken_reset=False):
    state = State(1, 0xA5)  # explicitly assumed, no power-on guarantee
    trace, early = [], []
    for inputs in STIMULUS:
        state, row, observation = step(state, inputs, broken_reset)
        trace.append(row)
        early.append(observation)
    return trace, early

trace, early = run()
assert trace == EXPECTED, (trace, EXPECTED)
# An edge-time observation is not the later settled observation: reset and
# first fill both expose stale valid (data are invalid when valid=0).
assert early[0][0] != EXPECTED[0][4]
assert early[1][0] != EXPECTED[1][4]
wrong_reset, _ = run(broken_reset=True)
assert wrong_reset[0] != EXPECTED[0] and wrong_reset[0][2:4] == (0x80, 0xA5)
print('EX-083: six host steps match independent expected rows; early-sample and reset-gating faults detected.')
print('No C# HDL, HDL simulator or co-simulation was executed.')
