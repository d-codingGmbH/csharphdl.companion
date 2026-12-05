"""Deliberate real-source defects and strict-boundary rejection probes."""
from oracles import suite

# Each item changes actual compiled C# source, then must fail at the stated gate.
MUTATIONS = [
    ('mux-selection', 'EX-002', 'Hw.Mux(Hw.Read(Select), Hw.Read(B),\n        Hw.Read(A))',
     'Hw.Mux(Hw.Read(Select), Hw.Read(A), Hw.Read(B))', 'BOOK_EXPECTATION_MISMATCH'),
    ('buffer-stall-overwrite', 'LP-01', '~Hw.Read(Reset) & takeIn',
     '~Hw.Read(Reset)', 'BOOK_EXPECTATION_MISMATCH'),
    ('buffer-reset-valid', 'LP-01', 'Hw.Mux(Hw.Read(Reset), Logic4.Zero,',
     'Hw.Mux(Hw.Read(Reset), Logic4.One,', 'BOOK_EXPECTATION_MISMATCH'),
    ('counter-wrap', 'EX-007', 'Hw.Equal(q, Hw.U<W3>(5))',
     'Hw.Equal(q, Hw.U<W3>(4))', 'BOOK_EXPECTATION_MISMATCH'),
    ('alu-unsigned-order', 'EX-116', 'Hw.UnsignedLessThan(a, b)',
     'Hw.UnsignedLessThan(b, a)', 'BOOK_EXPECTATION_MISMATCH'),
    ('nine-bypass-resolution', 'EX-110', 'Hw.Drive(Result, Hw.Read(Net))',
     'Hw.Drive(Result, Hw.Read(A))', 'BOOK_EXPECTATION_MISMATCH'),
    ('handshake-short-sync', 'EX-093', 'Hw.Mux(reset, Logic4.Zero, Hw.Q(R1))', 'Hw.Mux(reset, Logic4.Zero, Hw.Q(Request))', 'BOOK_EXPECTATION_MISMATCH'),
    ('fifo-no-full-gate', 'EX-095', 'Hw.Read(Offer) & ~Hw.Read(Full)', 'Hw.Read(Offer)', 'BOOK_EXPECTATION_MISMATCH'),
    ('unresolved-driver-slots', 'EX-113', 'Resolved<StdLogic9> Net', 'Signal<StdLogic9> Net', 'CHDL1098'),
    ('missing-local-default', 'EX-043', 'var y = Hw.Read(A);', 'Logic4 y;', 'CHDL1007'),
    ('missing-output-path', 'EX-043', 'Hw.Drive(Y, y);',
     'if (Hw.Is1(Hw.Read(Select))) Hw.Drive(Y, y);', 'CHDL1006'),
]


def jobs(entries):
    by_id = {entry['id']: entry for entry in entries}
    for name, ident, original, replacement, finding in MUTATIONS:
        entry = by_id[ident]
        yield name, {**{key: entry[key] for key in ('id', 'source', 'model', 'profile')},
                     'mutation': {'from': original, 'to': replacement}, 'cases': suite(ident)}, finding
    entry = by_id['EX-088']
    for unknown in 'XZ':
        yield 'strict-binary-' + unknown, {
            **{key: entry[key] for key in ('id', 'source', 'model', 'profile')},
            'cases': [{'inputs': {'V': unknown, 'Convert': '1'}}]}, 'Strict conversion refuses'
