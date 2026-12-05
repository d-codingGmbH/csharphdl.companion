#!/usr/bin/env python3
"""Arithmetic of an invented single-clock path; not a timing-tool run."""
from decimal import Decimal as D


def slacks(period, skew, setup_uncertainty, hold_uncertainty, qmax, qmin, dmax, dmin, setup, hold):
    setup_slack = period + skew - setup_uncertainty - setup - qmax - dmax
    hold_slack = qmin + dmin - skew - hold_uncertainty - hold
    return setup_slack, hold_slack


def example(skew='0.30', extra_max='0', extra_min='0'):
    return slacks(D('10'), D(skew), D('0.20'), D('0.10'), D('0.80'), D('0.20'),
                  D('8.00') + D(extra_max), D('0.20') + D(extra_min), D('1.00'), D('0.15'))

assert example() == (D('0.30'), D('-0.15'))
assert example(skew='0.50') == (D('0.50'), D('-0.35'))
assert example(extra_max='0.25', extra_min='0.20') == (D('0.05'), D('0.05'))
assert example(extra_max='0.35', extra_min='0.20') == (D('-0.05'), D('0.05'))
print('PASS: baseline, skew change, bounded delay and setup-regression counterexample')
print('Invented decimal arithmetic only; no STA, implementation or physical signoff.')
