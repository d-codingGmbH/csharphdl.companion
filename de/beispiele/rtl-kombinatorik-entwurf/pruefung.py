#!/usr/bin/env python3
"""EX-045: Hostcheck zweier getrennt formulierter Lehrfunktionen, keine HDL-Ausfuehrung."""


def decoder_implementation(enable, address):
    select = 0
    invalid = 0
    if enable:
        if address < 5:
            select = 1 << address
        else:
            invalid = 1
    return select, invalid


def priority_implementation(request):
    if request & 8:
        return 8, 1, 3
    if request & 4:
        return 4, 1, 2
    if request & 2:
        return 2, 1, 1
    if request & 1:
        return 1, 1, 0
    return 0, 0, 0


def decoder_reference(enable, address):
    # Jede Ausgabe einzeln als mathematischer Gleichheitsvergleich.
    bits = [int(enable == 1 and address == k) for k in range(5)]
    return sum(bit * 2**k for k, bit in enumerate(bits)), int(enable == 1 and address in (5, 6, 7))


def priority_reference(request):
    # Die Hoechstposition wird durch eine geordnete Menge ermittelt.
    active = [position for position in range(4) if (request // 2**position) % 2]
    return (2**max(active), 1, max(active)) if active else (0, 0, 0)


for enable in range(2):
    for address in range(8):
        assert decoder_implementation(enable, address) == decoder_reference(enable, address)
for request in range(16):
    assert priority_implementation(request) == priority_reference(request)

# Zwei Fehler unterscheiden: bitweises Durchreichen und LSB-Prioritaet.
assert priority_implementation(0b1010)[0] == 0b1000
assert 0b1010 != priority_reference(0b1010)[0]
assert (0b1010 & -0b1010) != priority_reference(0b1010)[0]
# Historie im absichtlich falschen Retentionsmodell: danach deaktivieren.
previous = decoder_reference(1, 2)[0]
bad_after_disable = previous
assert bad_after_disable == 0b00100 and decoder_reference(0, 2)[0] == 0
print('EX-045: 16 Decoder- und 16 Prioritaetsfaelle; drei Gegenfaelle bestanden.')
