#!/usr/bin/env python3
"""EX-103: check the structure of a fictional manifest. Its technical evidence is outside the scope of this check."""
import copy
import json
from pathlib import Path

CATEGORIES = {'function', 'reset', 'cdc', 'analog', 'fpga', 'timing'}
STATUSES = {'planned', 'passed', 'failed'}
INPUTS = {'system', 'profile'}


def validate(manifest):
    errors = []
    current = manifest.get('current', {})
    if set(current) != INPUTS or any(not isinstance(v, str) or not v.strip() for v in current.values()):
        errors.append('invalid-current-inputs')
    checks = manifest.get('checks', [])
    categories = {row.get('category') for row in checks}
    if not CATEGORIES <= categories:
        errors.append('missing-category')
    for row in checks:
        rid = row.get('requirement') or '?'
        if any(not isinstance(row.get(field), str) or not row[field].strip()
               for field in ('requirement', 'scenario', 'role')):
            errors.append(f'{rid}:missing-description')
        if row.get('category') not in CATEGORIES:
            errors.append(f'{rid}:unknown-category')
        status = row.get('status')
        if status not in STATUSES:
            errors.append(f'{rid}:unknown-status')
        inputs = row.get('inputs', {})
        if set(inputs) != INPUTS or any(not isinstance(v, str) or not v.strip() for v in inputs.values()):
            errors.append(f'{rid}:invalid-inputs')
        if inputs != current:
            errors.append(f'{rid}:stale-inputs')
        if status in {'passed', 'failed'}:
            if not isinstance(row.get('evidence'), str) or not row['evidence'].strip():
                errors.append(f'{rid}:missing-evidence')
        if status == 'planned' and row.get('evidence') is not None:
            errors.append(f'{rid}:planned-with-evidence')
    return errors


def expect_error(manifest, key):
    found = validate(manifest)
    if key not in found:
        raise AssertionError(f'expected {key}, got {found}')
    print('expected:', key)


if __name__ == '__main__':
    example = json.loads(Path(__file__).with_name('manifest.json').read_text(encoding='utf-8'))
    if validate(example):
        raise SystemExit(f'baseline invalid: {validate(example)}')
    if any(row['status'] != 'planned' for row in example['checks']):
        raise SystemExit('baseline must remain entirely planned')
    stale = copy.deepcopy(example)
    stale['checks'][0].update(status='passed', evidence='fictional-evidence-reference')
    stale['checks'][0]['inputs']['system'] = 'demo-system-v0'
    expect_error(stale, 'SYS-FUN:stale-inputs')
    unknown = copy.deepcopy(example)
    unknown['checks'][1]['status'] = 'green-ish'
    expect_error(unknown, 'SYS-RST:unknown-status')
    unsupported = copy.deepcopy(example)
    unsupported['checks'][2]['status'] = 'passed'
    expect_error(unsupported, 'SYS-CDC:missing-evidence')
    missing = copy.deepcopy(example)
    missing['checks'] = [c for c in missing['checks'] if c['category'] != 'analog']
    expect_error(missing, 'missing-category')
    print('PASS: manifest structurally valid; all real checks remain planned')
    print('Synthetic errors detected; no evidence content, EDA, CDC, FPGA or hardware was verified')
