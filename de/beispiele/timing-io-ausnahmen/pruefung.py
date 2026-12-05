#!/usr/bin/env python3
"""EX-074: Rationale Zeitrechnungen; keine statische Timing-Analyse."""
from fractions import Fraction as F


def n(value):
    return F(value)


def check():
    # Alle Werte sind Nanosekunden und gegenüber derselben Quelle gemessen.
    period = n('10')
    in_arrival_late = n('2') + n('4.5')
    in_required_late = period + n('.3') - n('.4') - n('.2')
    in_arrival_early = n('.5') + n('.7')
    in_required_early = n('.3') + n('.2') + n('.1')
    assert (in_arrival_late, in_required_late,
            in_required_late - in_arrival_late) == (n('6.5'), n('9.7'), n('3.2'))
    assert (in_arrival_early, in_required_early,
            in_arrival_early - in_required_early) == (n('1.2'), n('.6'), n('.6'))

    # Port-bezogener Output: kein externes Delay doppelt zählen.
    out_arrival_late = n('.8') + n('2')
    out_required_late = period + n('.1') - n('.2') - n('.4') - n('1.5')
    out_arrival_early = n('.2') + n('.3')
    out_required_early = n('.1') + n('.2') + n('.1') - n('.4')
    assert (out_arrival_late, out_required_late,
            out_required_late - out_arrival_late) == (n('2.8'), n('8'), n('5.2'))
    assert (out_arrival_early, out_required_early,
            out_arrival_early - out_required_early) == (n('.5'), n('0'), n('.5'))
    # Gleicher Sachverhalt am externen Empfänger statt am Port.
    assert out_required_late - out_arrival_late == (
        period + n('.1') - n('.2') - n('.4') -
        (out_arrival_late + n('1.5')))
    assert out_arrival_early - out_required_early == (
        out_arrival_early + n('.4') - (n('.1') + n('.2') + n('.1')))

    ready_late = n('2') + n('7.8')
    assert out_required_late - ready_late == n('-1.8')
    assert out_required_late - (n('2') + n('5')) == n('1')
    assert (n('.5') + n('.3')) - out_required_early == n('.8')

    # Zweitaktvertrag: nach Start bei 0 nächste Übernahme bei 20 ns,
    # nächster erlaubter Start ebenfalls bei 20 ns.
    multi_late = n('.8') + n('14.5')
    multi_setup = 2 * period + n('.3') - n('.4') - n('.2')
    multi_early = 2 * period + n('.2') + n('.4')
    multi_hold = 2 * period + n('.3') + n('.2') + n('.1')
    assert (multi_setup - multi_late, multi_early - multi_hold) == (n('4.4'), n('0'))
    # Ungültiger zusätzlicher Start bei 10 ns: frühe Änderung 10,6 ns,
    # lange vor dem Aufbauzeitfenster um die Flanke bei 20,3 ns.
    illegal_early = period + n('.2') + n('.4')
    assert illegal_early == n('10.6') and illegal_early < multi_setup
    # Setup 2 verlangt keinen naiven Verzicht auf Hold; bei weniger
    # minimaler Datenverzögerung wird derselbe Zweitaktpfad hold-negativ.
    assert 2 * period + n('.2') + n('.3') - multi_hold == n('-.1')
    print('EX-074: 4 I/O-Slacks, 3 Ready-Rechnungen und Setup/Hold des Zweitaktpfads bestanden')
    print('Gegenfälle erkannt: zusätzlicher Start bei 10 ns und Hold-Slack -0,1 ns')


if __name__ == '__main__':
    check()
