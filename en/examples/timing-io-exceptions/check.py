#!/usr/bin/env python3
"""EX-074: calculate timing using exact rational arithmetic without running static timing analysis."""
from fractions import Fraction as F


def n(value):
    return F(value)


def check():
    # All times are in nanoseconds and use the same reference.
    period = n('10')
    in_arrival_late = n('2') + n('4.5')
    in_required_late = period + n('.3') - n('.4') - n('.2')
    in_arrival_early = n('.5') + n('.7')
    in_required_early = n('.3') + n('.2') + n('.1')
    assert (in_arrival_late, in_required_late,
            in_required_late - in_arrival_late) == (n('6.5'), n('9.7'), n('3.2'))
    assert (in_arrival_early, in_required_early,
            in_arrival_early - in_required_early) == (n('1.2'), n('.6'), n('.6'))

    # At the output port, count each external delay only once.
    out_arrival_late = n('.8') + n('2')
    out_required_late = period + n('.1') - n('.2') - n('.4') - n('1.5')
    out_arrival_early = n('.2') + n('.3')
    out_required_early = n('.1') + n('.2') + n('.1') - n('.4')
    assert (out_arrival_late, out_required_late,
            out_required_late - out_arrival_late) == (n('2.8'), n('8'), n('5.2'))
    assert (out_arrival_early, out_required_early,
            out_arrival_early - out_required_early) == (n('.5'), n('0'), n('.5'))
    # Express the same timing check at the external receiver.
    assert out_required_late - out_arrival_late == (
        period + n('.1') - n('.2') - n('.4') -
        (out_arrival_late + n('1.5')))
    assert out_arrival_early - out_required_early == (
        out_arrival_early + n('.4') - (n('.1') + n('.2') + n('.1')))

    ready_late = n('2') + n('7.8')
    assert out_required_late - ready_late == n('-1.8')
    assert out_required_late - (n('2') + n('5')) == n('1')
    assert (n('.5') + n('.3')) - out_required_early == n('.8')

    # Under the two-cycle contract, a launch at 0 ns is captured at 20 ns.
    # The next permitted launch is also at 20 ns.
    multi_late = n('.8') + n('14.5')
    multi_setup = 2 * period + n('.3') - n('.4') - n('.2')
    multi_early = 2 * period + n('.2') + n('.4')
    multi_hold = 2 * period + n('.3') + n('.2') + n('.1')
    assert (multi_setup - multi_late, multi_early - multi_hold) == (n('4.4'), n('0'))
    # An illegal extra launch at 10 ns can change the data at 10.6 ns,
    # well before the setup window for the capture edge at 20.3 ns.
    illegal_early = period + n('.2') + n('.4')
    assert illegal_early == n('10.6') and illegal_early < multi_setup
    # The two-cycle setup exception still requires a hold check. A shorter minimum
    # data-path delay makes the hold slack of this same path negative.
    assert 2 * period + n('.2') + n('.3') - multi_hold == n('-.1')
    print('EX-074: verified 4 I/O slack values, 3 ready-path calculations and the setup and hold slack of the two-cycle path.')
    print('Detected an extra launch at 10 ns and a hold slack of -0.1 ns in the two counterexamples.')


if __name__ == '__main__':
    check()
