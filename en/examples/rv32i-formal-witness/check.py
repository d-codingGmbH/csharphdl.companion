#!/usr/bin/env python3
"""EX-131: bounded, deliberately tiny host model, not a formal engine."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import product
import json


@dataclass(frozen=True)
class Profile:
    model: str = 'lp01-request-abstract-v1'
    clock: str = 'rising-edge'
    reset: str = 'synchronous-active-high'
    values: str = 'two-state'
    property_id: str = 'valid-implies-no-accept-during-reset-v1'
    trigger: str = 'valid'
    horizon: int = 4
    fairness: str = 'none'
    initial_reset: bool = True
    reset_always: bool = False
    reset_never: bool = False
    ready_never: bool = False
    required: tuple = ('reset_end', 'transfer', 'trigger')
    budget: int = 1000
    mutation: str = 'none'


def identity(profile):
    data = json.dumps(asdict(profile), sort_keys=True, separators=(',', ':'))
    return sha256(data.encode('utf-8')).hexdigest()


def check(profile):
    """Enumerate whole input histories, retaining an actual trace for each claim.

    State before an edge is (seen_reset, done). Input reset and ready are sampled
    at the same edge as valid and acceptance. A reset clears done at that edge.
    There is no state merging. All admitted histories have exactly horizon edges.
    """
    if (profile.model != 'lp01-request-abstract-v1' or profile.clock != 'rising-edge'
        or profile.reset != 'synchronous-active-high' or profile.values != 'two-state'
        or (profile.property_id, profile.trigger) not in (
            ('valid-implies-no-accept-during-reset-v1', 'valid'),
            ('false-implies-no-accept-during-reset-v1', 'impossible'))
        or profile.fairness not in ('none', 'ready-infinitely-often')
        or profile.mutation not in ('none', 'accept-in-reset')
        or not 1 <= profile.horizon <= 5 or profile.budget < 1):
        raise ValueError('unsupported profile; refuse to check')

    # Each entry is (seen_reset, done, sampled input/output trace).
    frontier = [(False, False, ())]
    consumed = 0
    saw_bad = None
    covers = {'reset_end': None, 'transfer': None, 'trigger': None}
    # An edge is a pair (reset, ready); the finite exploration does NOT assume
    # fairness. Fairness is an infinite-trace condition, not a finite deadline.
    for edge in range(profile.horizon):
        next_frontier = []
        for seen_reset, done, trace in frontier:
            for reset, ready in product((False, True), repeat=2):
                consumed += 1
                if consumed > profile.budget:
                    return {'complete': False, 'safety': 'unknown',
                            'assumptions': 'unknown', 'covers': covers,
                            'bad': saw_bad, 'nodes': consumed - 1, 'histories': None,
                            'healthy': False, 'reason': 'budget-exhausted'}
                if (edge == 0 and profile.initial_reset and not reset
                    or profile.reset_always and not reset
                    or profile.reset_never and reset
                    or profile.ready_never and ready):
                    continue
                valid = seen_reset and not done and (not reset or profile.mutation == 'accept-in-reset')
                observed_transfer = valid and ready and not reset
                accepted = valid and ready and (not reset or profile.mutation == 'accept-in-reset')
                sample = (int(reset), int(ready), int(valid), int(observed_transfer), int(accepted))
                candidate = trace + (sample,)
                # Defining triggers on sampled inputs/outputs keeps the observation
                # phase explicit. A cover is existential; it is not a proof.
                hits = {
                    'reset_end': seen_reset and not reset,
                    'transfer': observed_transfer,
                    'trigger': valid if profile.trigger == 'valid' else valid and not valid,
                }
                for key, hit in hits.items():
                    if hit and covers[key] is None:
                        covers[key] = candidate
                if hits['trigger'] and accepted and reset and saw_bad is None:
                    saw_bad = candidate
                next_frontier.append((seen_reset or reset,
                                      False if reset else done or accepted,
                                      candidate))
        frontier = next_frontier
    # Only full-horizon traces establish bounded consistency. A witness found on
    # a partial history that cannot be extended must not make a profile green.
    # Assumptions here are pointwise; nonetheless recalculate covers and bad
    # exclusively from completed histories to preserve this general rule.
    covers = {'reset_end': None, 'transfer': None, 'trigger': None}
    saw_bad = None
    for _, _, trace in frontier:
        prior_reset = False
        for i, (reset, ready, valid, transfer, accepted) in enumerate(trace):
            hits = {'reset_end': prior_reset and not reset,
                    'transfer': bool(transfer),
                    'trigger': bool(valid) if profile.trigger == 'valid' else False}
            for key, hit in hits.items():
                if hit and (covers[key] is None or i + 1 < len(covers[key])):
                    covers[key] = trace[:i + 1]
            if hits['trigger'] and accepted and reset and (saw_bad is None or i + 1 < len(saw_bad)):
                saw_bad = trace[:i + 1]
            prior_reset = prior_reset or bool(reset)
    assumptions = 'consistent-bounded' if frontier else 'inconsistent-bounded'
    safety = 'fail' if saw_bad else ('pass-bounded' if frontier else 'vacuous')
    missing = [name for name in profile.required if covers.get(name) is None]
    healthy = bool(frontier) and safety == 'pass-bounded' and not missing
    return {'complete': True, 'safety': safety, 'assumptions': assumptions,
            'covers': covers, 'bad': saw_bad, 'nodes': consumed,
            'histories': len(frontier), 'healthy': healthy,
            'reason': 'healthy-bounded' if healthy else ('bad-state' if saw_bad else
                       ('inconsistent-assumptions' if not frontier else 'missing-witness:' + ','.join(missing)))}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run_tests():
    base = Profile()
    cases = [
        ('baseline', base, True, 'pass-bounded', 'consistent-bounded', (True, True, True), 'healthy-bounded', 128),
        ('fairness-does-not-change-finite-search', replace(base, fairness='ready-infinitely-often'), True,
         'pass-bounded', 'consistent-bounded', (True, True, True), 'healthy-bounded', 128),
        ('reset-stuck', replace(base, reset_always=True), False, 'pass-bounded',
         'consistent-bounded', (False, False, False), 'missing-witness:reset_end,transfer,trigger', 16),
        ('ready-stuck', replace(base, ready_never=True), False, 'pass-bounded',
         'consistent-bounded', (True, False, True), 'missing-witness:transfer', 8),
        ('contradictory-reset', replace(base, reset_always=True, reset_never=True), False, 'vacuous',
         'inconsistent-bounded', (False, False, False), 'inconsistent-assumptions', 0),
        ('unreachable-property-trigger', replace(base, trigger='impossible', property_id='false-implies-no-accept-during-reset-v1'), False, 'pass-bounded',
         'consistent-bounded', (True, True, False), 'missing-witness:trigger', 128),
        ('required-unknown-witness', replace(base, required=base.required + ('commit',)), False, 'pass-bounded',
         'consistent-bounded', (True, True, True), 'missing-witness:commit', 128),
        ('timeout', replace(base, budget=1), False, 'unknown', 'unknown', (False, False, False),
         'budget-exhausted', None),
        ('accept-in-reset', replace(base, mutation='accept-in-reset'), False, 'fail',
         'consistent-bounded', (True, True, True), 'bad-state', 128),
    ]
    ids = set()
    for name, profile, expected_healthy, expected_safety, expected_assumptions, expected_covers, reason, histories in cases:
        result = check(profile)
        ident = identity(profile)
        require(ident not in ids, name + ': profile identity collision')
        ids.add(ident)
        require(result['healthy'] == expected_healthy, name + ': healthy mismatch')
        require(result['safety'] == expected_safety, name + ': safety mismatch')
        require(result['assumptions'] == expected_assumptions, name + ': assumption mismatch')
        require(tuple(result['covers'][key] is not None for key in ('reset_end', 'transfer', 'trigger')) == expected_covers,
                name + ': cover mismatch')
        require(result['reason'] == reason, name + ': reason mismatch')
        require(result['histories'] == histories, name + ': full history count mismatch')
        if name == 'baseline':
            # Independently fixed shortest-prefix witness: reset then a valid
            # accepted request. Tuple fields are reset, ready, valid, transfer, accepted.
            require(result['covers']['reset_end'] == ((1, 0, 0, 0, 0), (0, 0, 1, 0, 0)), 'reset witness mismatch')
            require(result['covers']['trigger'] == ((1, 0, 0, 0, 0), (0, 0, 1, 0, 0)), 'trigger witness mismatch')
            require(result['covers']['transfer'] == ((1, 0, 0, 0, 0), (0, 1, 1, 1, 1)), 'transfer witness mismatch')
        if name == 'accept-in-reset':
            require(result['bad'] == ((1, 0, 0, 0, 0), (1, 1, 1, 0, 1)), 'bad-state witness mismatch')
        print(f'{name}: {result["reason"]}, safety={result["safety"]}, '
              f'assumptions={result["assumptions"]}, histories={result["histories"]}, profile={ident[:12]}')
    # Unsupported bounds / semantic choices must fail closed even under python -O.
    for malformed in (replace(base, horizon=0), replace(base, horizon=6),
                      replace(base, values='nine-state'), replace(base, fairness='magic'),
                      replace(base, budget=0), replace(base, trigger='impossible')):
        try:
            check(malformed)
        except ValueError:
            continue
        raise RuntimeError('unsupported profile was accepted')
    print('PASS: nine bounded profiles, fixed witnesses and six rejected profiles')


if __name__ == '__main__':
    run_tests()
