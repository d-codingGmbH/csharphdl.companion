#!/usr/bin/env python3
"""EX-078: calculate timing slack for a finite set of fictional scenarios without running EDA tools."""
from fractions import Fraction as F


def ns(text):
    return F(str(text))


# (Mode, PVT, Period, Skew, Setup, Usetup, CQmax, Datamax,
#  Hold, Uhold, CQmin, Datamin, expected setup, expected hold)
ROWS = (
    ('functional', 'slow', '10', '.2', '.3', '.1', '1.1', '8.8', '.2', '.05', '.45', '.6', '-.1', '.6'),
    ('functional', 'fast', '10', '.25', '.25', '.1', '.7', '5.8', '.15', '.05', '.15', '.25', '3.4', '-.05'),
    ('scan-shift', 'slow', '40', '.1', '.25', '.1', '1.2', '20', '.15', '.05', '.5', '.8', '18.55', '1'),
    ('scan-shift', 'fast', '40', '.25', '.25', '.1', '.7', '12', '.15', '.05', '.15', '.2', '27.2', '-.1'),
)
REQUIRED = {(mode, corner) for mode in ('functional', 'scan-shift')
            for corner in ('slow', 'fast')}


def evaluate(row):
    mode, corner, *values = row
    (period, skew, setup, us, cqmax, pathmax,
     hold, uh, cqmin, pathmin, expected_setup, expected_hold) = map(ns, values)
    setup_slack = (period + skew - setup - us) - (cqmax + pathmax)
    hold_slack = (cqmin + pathmin) - (skew + hold + uh)
    assert (setup_slack, hold_slack) == (expected_setup, expected_hold)
    return mode, corner, setup_slack, hold_slack


def report_is_current(report, mode, corner):
    # Compare the identifiers in the model fields. These fictional IDs are labels, not checksums.
    return (report['netlist'] == 'NL-02' and report['constraints'] == f'C-{mode}-02'
            and report['library'] == f'LIB-{corner}-02'
            and report['rc_max'] == 'RC-MAX-02' and report['rc_min'] == 'RC-MIN-02')


def matrix_complete(rows):
    keys = [(row[0], row[1]) for row in rows]
    return len(keys) == len(set(keys)) and set(keys) == REQUIRED


def main():
    assert matrix_complete(ROWS)
    for row in ROWS:
        mode, corner, setup, hold = evaluate(row)
        print(f'{mode}/{corner}: setup={float(setup):+.2f} ns, hold={float(hold):+.2f} ns')
        current = dict(netlist='NL-02', constraints=f'C-{mode}-02',
                       library=f'LIB-{corner}-02', rc_max='RC-MAX-02', rc_min='RC-MIN-02')
        assert report_is_current(current, mode, corner)
        assert not report_is_current(dict(current, netlist='NL-01'), mode, corner)
        assert not report_is_current(dict(current, constraints='C-functional-02')
                                     if mode == 'scan-shift' else dict(current, library='LIB-fast-02')
                                     if corner == 'slow' else dict(current, rc_max='RC-OLD'), mode, corner)
    assert not matrix_complete(ROWS[:-1])
    assert not matrix_complete(ROWS + (ROWS[0],))
    print('Checked 4 timing scenarios and 8 slack values. Detected missing and duplicate views, stale references and incorrect view assignments.')


if __name__ == '__main__':
    main()
