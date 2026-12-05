"""EX-061: independent finite host check of the specified example traces."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    reset: int
    valid: int
    ready: int
    data: int


def evaluate(samples, wrong_antecedent=False):
    activated = cancelled = checked = failed = 0
    for current, following in zip(samples, samples[1:]):
        # The deliberate mutation incorrectly tests ready where the property requires not ready.
        trigger = current.valid and (current.ready if wrong_antecedent else not current.ready)
        if not current.reset and trigger:
            activated += 1
            if following.reset:
                cancelled += 1
            else:
                checked += 1
                if not following.valid or following.data != current.data:
                    failed += 1
    return activated, cancelled, checked, failed


def main():
    good = [Sample(0, 1, 0, 0xed), Sample(0, 1, 0, 0xed), Sample(0, 1, 1, 0xed)]
    bad = [Sample(0, 1, 0, 0xed), Sample(0, 1, 0, 0xed), Sample(0, 1, 1, 0xcb)]
    vacuous = [Sample(0, 1, 1, 0xed), Sample(0, 0, 1, 0), Sample(0, 0, 1, 0)]
    cancelled = [Sample(0, 1, 0, 0xed), Sample(1, 0, 0, 0), Sample(0, 0, 1, 0)]
    dropped_valid = [Sample(0, 1, 0, 0xed), Sample(0, 0, 0, 0xed)]
    reset_start = [Sample(1, 1, 0, 0xed), Sample(0, 0, 0, 0)]
    # These expected results were derived by hand from the tables.
    for name, trace, expected in [
        ('hold', good, (2, 0, 2, 0)),
        ('changed data', bad, (2, 0, 2, 1)),
        ('never triggered', vacuous, (0, 0, 0, 0)),
        ('reset cancellation', cancelled, (1, 1, 0, 0)),
        ('valid dropped', dropped_valid, (1, 0, 1, 1)),
        ('reset start', reset_start, (0, 0, 0, 0)),
    ]:
        actual = evaluate(trace)
        assert actual == expected, (name, actual, expected)
        print(f'{name}: activated/cancelled/checked/failed={actual}')
    wrong = evaluate(bad, wrong_antecedent=True)
    assert wrong == (0, 0, 0, 0)
    print(f'wrong antecedent on changed-data trace: {wrong} (vacuous)')
    # A finite wait leaves open whether the pending transfer will ever complete.
    unfair_prefix = [Sample(0, 1, 0, 0xed)] * 6
    assert evaluate(unfair_prefix) == (5, 0, 5, 0)
    print('unfair-prefix: five hold checks; eventual delivery remains undecided')


if __name__ == '__main__':
    main()
