#!/usr/bin/env python3
"""EX-039: separate Python host model; no C# HDL elaboration is performed."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Connection:
    bank: int
    channel: int
    source_width: int
    target_bits: tuple[int, ...]


def example_connections(n: int, k: int, w: int) -> list[Connection]:
    """Construct a flat review fixture by consuming the bus in W-bit chunks."""
    remaining = iter(range(n * k * w))
    return [Connection(b, c, w, tuple(next(remaining) for _ in range(w)))
            for b in range(n) for c in range(k)]


def check(n: int, k: int, w: int, connections: list[Connection]) -> list[str]:
    """Validate a supplied connection table; report local paths and violated rules."""
    if any(type(x) is not int or x <= 0 for x in (n, k, w)):
        return ["parameter: N, K and W must be positive integers"]
    errors: list[str] = []
    names: set[tuple[int, int]] = set()
    used: dict[int, str] = {}
    for conn in connections:
        path = f"top.bank[{conn.bank}].channel[{conn.channel}].data"
        key = (conn.bank, conn.channel)
        if not (0 <= conn.bank < n and 0 <= conn.channel < k):
            errors.append(f"{path}: instance index out of range")
        elif key in names:
            errors.append(f"{path}: duplicate instance index")
        else:
            names.add(key)
        if conn.source_width != w or len(conn.target_bits) != w:
            errors.append(f"{path}: width conflict: source={conn.source_width}, "
                          f"target={len(conn.target_bits)}, expected={w}")
        if len(conn.target_bits) != len(set(conn.target_bits)):
            errors.append(f"{path}: repeated target bit within connection")
        for bit in conn.target_bits:
            if bit < 0 or bit >= n * k * w:
                errors.append(f"{path}: target index {bit} out of range")
            elif bit in used:
                errors.append(f"{path}: target index {bit} already used by {used[bit]}")
            else:
                used[bit] = path
        # Check position and bit order as well as uniqueness and coverage.
        if 0 <= conn.bank < n and 0 <= conn.channel < k:
            base = (conn.bank * k + conn.channel) * w
            if conn.target_bits != tuple(range(base, base + w)):
                errors.append(f"{path}: target slice or bit order differs from contract")
    expected_names = {(b, c) for b in range(n) for c in range(k)}
    for b, c in sorted(expected_names - names):
        errors.append(f"top.bank[{b}].channel[{c}].data: missing connection")
    missing_bits = set(range(n * k * w)) - used.keys()
    if missing_bits:
        errors.append(f"top.data: missing target indices {sorted(missing_bits)}")
    return errors


def main() -> None:
    cases = [
        (2, 3, 4, 9, 24,
         [(0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11),
          (12, 13, 14, 15), (16, 17, 18, 19), (20, 21, 22, 23)]),
        (3, 2, 8, 10, 48,
         [tuple(range(0, 8)), tuple(range(8, 16)), tuple(range(16, 24)),
          tuple(range(24, 32)), tuple(range(32, 40)), tuple(range(40, 48))]),
    ]
    for n, k, w, expected_count, expected_width, expected_slices in cases:
        records = example_connections(n, k, w)
        assert 1 + n + len(records) == expected_count
        assert n * k * w == expected_width
        assert [r.target_bits for r in records] == expected_slices
        assert not check(n, k, w, records)
        print(f"PASS: N={n}, K={k}, W={w}: {expected_count} instances; "
              f"top.data width={expected_width}; {len(records)} slices")

    good = example_connections(2, 3, 4)
    bad_width = good.copy()
    bad_width[0] = replace(bad_width[0], source_width=3)
    width_errors = check(2, 3, 4, bad_width)
    assert any('bank[0].channel[0]' in x and 'width conflict' in x for x in width_errors)
    print('PASS: negative width case:', width_errors[0])

    bad_index = good.copy()
    bad_index[1] = replace(bad_index[1], target_bits=(0, 5, 6, 7))
    index_errors = check(2, 3, 4, bad_index)
    assert any('bank[0].channel[1]' in x and 'target index 0 already used' in x
               for x in index_errors)
    print('PASS: negative index case:', next(x for x in index_errors if 'already used' in x))

    bad_local_index = good.copy()
    bad_local_index[3] = replace(bad_local_index[3], channel=3)
    assert any('bank[1].channel[3]' in x and 'instance index out of range' in x
               for x in check(2, 3, 4, bad_local_index))

    bad_order = good.copy()
    bad_order[2] = replace(bad_order[2], target_bits=tuple(reversed(good[2].target_bits)))
    assert any('bit order differs' in x for x in check(2, 3, 4, bad_order))
    assert check(0, 3, 4, []) == ['parameter: N, K and W must be positive integers']
    assert any('missing connection' in x for x in check(2, 3, 4, good[:-1]))
    print('PASS: reordered bits, invalid parameters, and missing connection rejected; '
          'no HDL execution performed.')


if __name__ == '__main__':
    main()
