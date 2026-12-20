"""EX-157. Pin vectors and an independent one-slot transaction checker.

Every rising edge has two samples. Inputs other than Clock stay fixed across
the pair. Transfers use the first sample only. Reset cancels transfers, not
the combinational signals visible at either sample.
"""
from collections import deque


NAMES = ('Bypass', 'Registered')
INPUTS = ('Reset', 'InValid', 'OutReady', 'Data')
PINS = ('Clock', *INPUTS, 'Value', 'InReady', 'OutValid')
EXAMPLE = (0x12, 0x34, 0x56)


def vectors(name):
    """Return all pins as binary strings, most significant bit first."""
    if name not in NAMES:
        raise ValueError(name)
    bypass = name == 'Bypass'
    rows = []
    full = False
    saved = 0

    def step(data, valid, ready, reset=False):
        nonlocal full, saved

        def sample(clock):
            return {
                'Clock': clock,
                'Reset': str(int(reset)),
                'InValid': str(int(valid)),
                'OutReady': str(int(ready)),
                'Data': f'{data:08b}',
                'Value': f'{data if bypass and not full else saved:08b}',
                'InReady': str(int(not full or (not bypass and ready))),
                'OutValid': str(int(full or (bypass and valid))),
            }

        before = sample('0')
        if reset:
            full, saved = False, 0
        elif bypass:
            if not full and valid and not ready:
                saved = data
            full = (full or valid) and not ready
        elif not full or ready:
            full = valid
            if valid:
                saved = data
        rows.extend((before, sample('1')))
        return not reset and valid and before['InReady'] == '1'

    def stream(words, blocked, cycles):
        """Keep the same offer until this particular buffer accepts it."""
        source = deque(words)
        for t in range(cycles):
            data = source[0] if source else (0xD0 + t) & 255
            if step(data, bool(source), t not in blocked):
                source.popleft()
        if source or full:
            raise ValueError('test interval too short')

    # Each interval ends with at least one empty edge.
    stream(EXAMPLE, {1, 2}, 7)
    stream(EXAMPLE, set(), 5)
    stream((0, 0xFF, 0x80, 1, 0xAA, 0x55, 0x55, 0xFE), range(0, 16, 2), 17)
    stream(range(0x20, 0x30), {3, 4, 5, 9}, 22)

    # The old A5 must survive a stall, then disappear on synchronous reset.
    step(0xA5, True, False)
    step(0xD6, True, False)
    step(0xD6, True, True, reset=True)
    step(0x3C, False, False)
    step(0xBD, True, True, reset=True)
    stream((0xE7, 0x00, 0x74), {0, 1}, 7)
    return rows


def check(name, rows):
    """Check pin shape, flow control, order, held offers and final drain.

    The queue represents accepted, undelivered transactions. Its contents
    come entirely from observed transfers. No register model is stepped.
    """
    if name not in NAMES:
        raise ValueError(name)
    if not rows or len(rows) % 2:
        raise ValueError('expected complete sample pairs')
    registered = name == 'Registered'
    pending = deque()
    accepted = delivered = canceled = 0
    last_input = '00000000'
    held_input = held_output = None

    for index, pins in enumerate(rows):
        edge, post = divmod(index, 2)
        if set(pins) != set(PINS):
            raise ValueError('wrong pin set', index)
        for pin, bits in pins.items():
            width = 8 if pin in ('Data', 'Value') else 1
            if not isinstance(bits, str) or len(bits) != width or set(bits) - {'0', '1'}:
                raise ValueError('invalid pin', index, pin, bits)
        if pins['Clock'] != str(post):
            raise ValueError('wrong clock phase', index)
        if post and any(pins[p] != rows[index - 1][p] for p in INPUTS):
            raise ValueError('inputs changed across edge', edge)

        reset = pins['Reset'] == '1'
        valid = pins['InValid'] == '1'
        ready = pins['OutReady'] == '1'
        offer = pins['Data'] if valid else None
        result = pins['Value'] if pins['OutValid'] == '1' else None
        if not reset:
            if held_input is not None and held_input != offer:
                raise ValueError('unstable input', edge)
            if held_output is not None and held_output != result:
                raise ValueError('unstable output', edge)

        # The head has priority. Only the empty bypass can offer a new
        # input before it gets a place in the transaction queue.
        expected = pending[0] if pending else (None if registered else offer)
        if expected is not None and result is None:
            raise ValueError('lost word', edge, expected)
        if result != expected:
            raise ValueError('unexpected output', edge, expected, result)
        if result is None:
            idle_value = last_input if registered else pins['Data']
            if pins['Value'] != idle_value:
                raise ValueError('wrong idle value', edge)
        can_accept = not pending or (registered and ready)
        if (pins['InReady'] == '1') != can_accept:
            raise ValueError('wrong input readiness', edge)
        if post:
            continue
        if reset:
            canceled += len(pending)
            pending.clear()
            last_input = '00000000'
            held_input = held_output = None
            continue

        take = valid and can_accept
        send = result is not None and ready
        if take:
            pending.append(offer)
            last_input = offer
            accepted += 1
        if send:
            if not pending or pending.popleft() != result:
                raise ValueError('out of order', edge)
            delivered += 1
        if len(pending) > 1:
            raise ValueError('overflow', edge)
        held_input = offer if not take else None
        held_output = result if not send else None

    if pending or held_input is not None or accepted != delivered + canceled:
        raise ValueError('incomplete drain')
    return dict(edges=len(rows) // 2, accepted=accepted,
                delivered=delivered, canceled=canceled)


def negative_probe(name):
    """Require a missing offer and a changed stalled byte to fail separately."""
    good = vectors(name)
    check(name, good)
    # First delivery of the free run, and the second blocked EX-157 edge.
    free = 7 if name == 'Bypass' else 8
    for edge, pin, bad, reason in [
            (free, 'OutValid', '0', 'lost word'),
            (2, 'Value', '11111111', 'unstable output')]:
        changed = [row.copy() for row in good]
        changed[2 * edge][pin] = bad
        try:
            check(name, changed)
        except ValueError as error:
            if error.args[:2] != (reason, edge):
                raise
        else:
            raise AssertionError(('fault escaped', name, reason))
    return True


if __name__ == '__main__':
    for model in NAMES:
        print(model, check(model, vectors(model)), 'negative probes', negative_probe(model))
