#!/usr/bin/env python3
"""Structural validation of a fictional decision plan, not technical sign-off."""
import argparse
import copy
import json
from pathlib import Path

ROLES = {'interface', 'verification', 'integration'}
RISKS = {'license', 'libraries', 'ports', 'timing', 'visibility', 'verification'}
CHECKS = {'port-map', 'reset', 'stall', 'simultaneous-transfer', 'functional-oracle', 'timing'}
ROUTES = {'foreign-wrapper', 'semantic-target', 'netlist'}
TRIGGERS = {'license-denied', 'model-unavailable', 'reset-mismatch', 'stall-mismatch', 'timing-failure'}

def exact_unique_list(value, expected, label):
    if not isinstance(value, list) or any(not isinstance(x, str) for x in value) or len(value) != len(expected) or set(value) != expected:
        raise ValueError(f'{label}: missing, duplicate or unexpected value')

def validate(plan):
    if set(plan) != {'profile', 'contract', 'roles', 'risk_categories', 'checks', 'routes', 'rollback_triggers'}:
        raise ValueError('plan fields differ from fixed teaching profile')
    if plan['profile'] != 'EX-090-fictional' or plan['contract'] != 'LP-01-binary':
        raise ValueError('unknown profile or contract')
    exact_unique_list(plan['roles'], ROLES, 'roles')
    exact_unique_list(plan['risk_categories'], RISKS, 'risks')
    exact_unique_list(plan['checks'], CHECKS, 'checks')
    exact_unique_list(plan['rollback_triggers'], TRIGGERS, 'rollback triggers')
    routes = plan['routes']
    if not isinstance(routes, list) or len(routes) != len(ROUTES):
        raise ValueError('three distinct routes required')
    for row in routes:
        if not isinstance(row, dict) or set(row) != {'name', 'evidence', 'decision'}:
            raise ValueError('invalid route fields')
        if row['evidence'] != 'not-run' or row['decision'] != 'undecided':
            raise ValueError('unsupported claimed evidence or decision')
    exact_unique_list([row['name'] for row in routes], ROUTES, 'routes')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inject-fault', choices=('missing-route', 'missing-role', 'missing-risk', 'missing-check', 'bad-status', 'missing-rollback'))
    args = parser.parse_args()
    plan = copy.deepcopy(json.loads((Path(__file__).parent / 'plan.json').read_text(encoding='utf-8')))
    if args.inject_fault == 'missing-route': plan['routes'].pop()
    if args.inject_fault == 'missing-role': plan['roles'].remove('verification')
    if args.inject_fault == 'missing-risk': plan['risk_categories'].remove('license')
    if args.inject_fault == 'missing-check': plan['checks'].remove('stall')
    if args.inject_fault == 'bad-status': plan['routes'][0]['evidence'] = 'pass'
    if args.inject_fault == 'missing-rollback': plan['rollback_triggers'].remove('reset-mismatch')
    try:
        validate(plan)
    except (KeyError, TypeError, ValueError) as error:
        print(f'FAIL: {error}; fictional plan validation only')
        return 1
    print('PASS: required plan fields; evidence remains not-run; no technical sign-off')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
