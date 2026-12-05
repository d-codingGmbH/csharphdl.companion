#!/usr/bin/env python3
"""EX-111: independently check a fictional, configuration-bound migration file."""
import copy
import json
import runpy
from pathlib import Path

if not __debug__:
    raise SystemExit('Run without Python optimization (-O or -OO): checks require assertions.')

CONFIG_KEYS = ('id', 'channels', 'width', 'mode', 'static')
EXPECTED_PATHS = [
    {'source_path': 'gen[0]', 'target_path': 'lane[0]', 'source_range': '0..7', 'target_range': '0..7'},
    {'source_path': 'gen[1]', 'target_path': 'lane[1]', 'source_range': '8..15', 'target_range': '8..15'},
]
EXPECTED_PROFILE = 'binary-after-edge-settled-v1'
EXPECTED_TRACES = {
    'COPY': ['00000000', '00000301', '00000302'],
    'INVERT': ['00000000', '0000FCFE', '0000FCFD'],
}
EXPECTED_INPUTS = [
    {'reset': True, 'enable': 0, 'data': [0, 0, 0, 0]},
    {'reset': False, 'enable': 3, 'data': [1, 3, 0, 0]},
    {'reset': False, 'enable': 1, 'data': [2, 9, 0, 0]},
]


def reusable(report, current_configuration, current_profile):
    """Compare all bound parameters, not the unverified source label alone."""
    return (report['report_configuration'] == current_configuration['id']
            and report['report_parameters'] == {k: current_configuration[k] for k in CONFIG_KEYS}
            and report['profile'] == current_profile)


def independent_trace(configuration, stimulus):
    """Integer host model, independent of the fixture's expected result lists."""
    values = [0] * configuration['channels']
    outputs = []
    for item in stimulus:
        next_values = values[:]
        for i in range(configuration['channels']):
            if item['reset']:
                next_values[i] = 0
            elif (item['enable'] // 2**i) % 2:
                value = item['data'][i]
                next_values[i] = 255 - value if configuration['mode'] == 'INVERT' else value
        values = next_values
        outputs.append(f'{sum(v * 256**i for i, v in enumerate(values)):08X}')
    return outputs


def admission(configuration):
    if (configuration['static'] is not True or type(configuration['channels']) is not int
            or not 0 <= configuration['channels'] <= 4 or configuration['width'] != 8
            or configuration['mode'] not in ('COPY', 'INVERT')
            or configuration.get('active_unknown', False)):
        return 'blocked'
    return 'accepted'


def convert_to_binary(profile, value):
    result = profile[value]
    if result == 'reject':
        raise ValueError('unknown or high-impedance value cannot be converted')
    return result


def inspect_case(artifact):
    """Return independently named, nonempty evidence failures for this teaching fixture."""
    failures = []
    cfg = artifact['configuration']
    obs = artifact['observations']
    alt = artifact['alternative']
    if artifact['kind'] != 'fiktive-migrationsakte-sollwerte':
        failures.append('case-kind')
    if artifact['source'] != {'library': 'teaching_lib', 'top': 'SensorBank', 'architecture': 'rtl_generate'}:
        failures.append('source-identity')
    if cfg != {'id': 'A-copy-two', 'channels': 2, 'width': 8, 'mode': 'COPY', 'static': True}:
        failures.append('configuration')
    if artifact['selected_branch'] != cfg['mode']:
        failures.append('selected-branch')
    if artifact['mapping'] != EXPECTED_PATHS:
        failures.append('mapping')
    prov = artifact['provenance']
    if (prov['present_in_fixture'] != ['top', 'library', 'architecture', 'selected_branch', 'source_paths', 'bit_ranges']
            or prov['unavailable'] != ['source_file_digest', 'actual_tool_run', 'original_parameter_expression']
            or prov['identifier_authenticated'] is not False or prov['claimed_identifier'] != 'unverified-claim-A'):
        failures.append('provenance')
    if (obs['kind'] != 'specified-expected-values-only' or obs['actual_runs'] != []
            or obs['profile'] != EXPECTED_PROFILE or not reusable(obs, cfg, EXPECTED_PROFILE)):
        failures.append('observation-binding')
    if obs['stimulus'] != EXPECTED_INPUTS:
        failures.append('stimulus')
    if obs['expected'] != {name: EXPECTED_TRACES['COPY'] for name in ('original', 'target', 'reexport')}:
        failures.append('three-model-expectations')
    if independent_trace(cfg, EXPECTED_INPUTS) != EXPECTED_TRACES['COPY']:
        failures.append('copy-trace')
    if (any(alt[key] != value for key, value in {'id': 'B-invert-two', 'channels': 2, 'width': 8,
                                                  'mode': 'INVERT', 'static': True, 'selected_branch': 'INVERT'}.items())
            or alt['kind'] != 'fiktive-migrationsakte-sollwerte' or alt['source'] != artifact['source']
            or alt['mapping'] != EXPECTED_PATHS or alt['claimed_identifier'] != 'unverified-claim-B'
            or alt['identifier_authenticated'] is not False or alt['actual_runs'] != []
            or alt['expected'] != {name: EXPECTED_TRACES['INVERT'] for name in ('original', 'target', 'reexport')}
            or not reusable(alt, alt, EXPECTED_PROFILE)
            or independent_trace(alt, EXPECTED_INPUTS) != EXPECTED_TRACES['INVERT']):
        failures.append('alternative')
    cases = artifact['negative_configurations']
    if ([case['id'] for case in cases] != ['dynamic-mode', 'invalid-width', 'unknown-active']
            or any(case['outcome'] != 'blocked' or admission(case) != 'blocked' for case in cases)):
        failures.append('blocked-cases')
    if artifact['conversion_profile'] != {'U': 'X', 'X': 'X', '0': '0', '1': '1', 'Z': 'Z',
                                          'W': 'X', 'L': '0', 'H': '1', '-': 'X'}:
        failures.append('conversion-profile')
    if artifact['binary_policy'] != {'0': 0, '1': 1, 'X': 'reject', 'Z': 'reject'}:
        failures.append('binary-policy')
    return failures


def main():
    artifact = json.loads((Path(__file__).parent / 'case-record.json').read_text(encoding='utf-8'))
    assert inspect_case(artifact) == []
    cfg, report = artifact['configuration'], artifact['observations']
    assert reusable(report, cfg, EXPECTED_PROFILE)
    changed_count = dict(cfg, channels=3)  # unchanged label cannot rescue changed configuration
    assert not reusable(report, changed_count, EXPECTED_PROFILE)
    assert not reusable(report, cfg, 'different-observation-profile')
    assert admission(dict(cfg, active_unknown=True)) == 'blocked'
    assert admission(dict(cfg, channels=3)) == 'accepted'
    assert admission(artifact['alternative']) == 'accepted'
    conversion = artifact['conversion_profile']
    assert [conversion[value] for value in ('H', 'L', 'U', 'W', '-')] == ['1', '0', 'X', 'X', 'X']
    assert conversion['H'] == conversion['1'] and conversion['L'] == conversion['0']
    binary = artifact['binary_policy']
    assert convert_to_binary(binary, '0') == 0 and convert_to_binary(binary, '1') == 1
    for value in ('X', 'Z'):
        try:
            convert_to_binary(binary, value)
        except ValueError:
            pass
        else:
            raise AssertionError(f'unsafe binary conversion accepted {value}')
    resolution = runpy.run_path(str(Path(__file__).parent.parent / 'nine-state-resolution' / 'check.py'))['resolve']
    assert resolution(('-',)) == '-' and resolution(('Z', '-')) == 'X'

    def mutation_mapping_missing(a):
        a['mapping'].pop()
    def mutation_mapping_swapped(a):
        a['mapping'][0]['target_path'], a['mapping'][1]['target_path'] = 'lane[1]', 'lane[0]'
    def mutation_false_origin(a):
        a['provenance']['identifier_authenticated'] = True
    def mutation_wrong_branch(a):
        a['selected_branch'] = 'INVERT'
    def mutation_wrong_target_trace(a):
        a['observations']['expected']['target'][1] = '00000101'
    def mutation_empty_expectations(a):
        a['observations']['expected'] = {}
    def mutation_claim_real_run(a):
        a['observations']['actual_runs'].append('invented')
    def mutation_stale_report(a):
        a['observations']['report_parameters']['channels'] = 3
    def mutation_wrong_observation(a):
        a['observations']['profile'] = 'before-edge'
    def mutation_unknown_structure_dropped(a):
        a['negative_configurations'][2]['outcome'] = 'accepted'
    def mutation_wrong_binary(a):
        a['binary_policy']['X'] = 0
    def mutation_wrong_conversion(a):
        a['conversion_profile']['H'] = 'X'
    def mutation_alternative_reuses_a(a):
        a['alternative']['report_configuration'] = 'A-copy-two'
    faults = [
        (mutation_mapping_missing, 'mapping'), (mutation_mapping_swapped, 'mapping'),
        (mutation_false_origin, 'provenance'), (mutation_wrong_branch, 'selected-branch'),
        (mutation_wrong_target_trace, 'three-model-expectations'), (mutation_empty_expectations, 'three-model-expectations'),
        (mutation_claim_real_run, 'observation-binding'), (mutation_stale_report, 'observation-binding'),
        (mutation_wrong_observation, 'observation-binding'), (mutation_unknown_structure_dropped, 'blocked-cases'),
        (mutation_wrong_binary, 'binary-policy'), (mutation_wrong_conversion, 'conversion-profile'),
        (mutation_alternative_reuses_a, 'alternative'),
    ]
    for mutate, expected_failure in faults:
        changed = copy.deepcopy(artifact)
        mutate(changed)
        failures = inspect_case(changed)
        assert expected_failure in failures, (mutate.__name__, expected_failure, failures)
    print('PASS: separate A/B expected traces, 3 model expectations per case, two path/bit mappings')
    print(f'PASS: stale count/profile, 3 blocked cases, value boundary, {len(faults)} executed mutations')
    print('Fictional host-only checks: no real import, simulator, C# HDL, EDA, or hardware execution.')


if __name__ == '__main__':
    main()
