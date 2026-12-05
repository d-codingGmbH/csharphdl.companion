#!/usr/bin/env python3
"""EX-079: Dateibytes und Berichtsbindung prüfen; kein EDA-Werkzeuglauf."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(root, approved):
    """Vergleiche die drei Bytesätze und dann den dokumentierten Netzlistenbezug."""
    for name in ('quelle.txt', 'netzliste.txt', 'bericht.json'):
        if digest(root / name) != approved[name]:
            raise ValueError(f'artefaktidentitaet: {name}')
    report = json.loads((root / 'bericht.json').read_text(encoding='utf-8'))
    if report['netzliste_sha256'] != digest(root / 'netzliste.txt'):
        raise ValueError('bericht_netlist_veraltet')


def expect_error(root, approved, expected):
    try:
        verify(root, approved)
    except ValueError as exc:
        assert str(exc) == expected, (str(exc), expected)
    else:
        raise AssertionError(f'Fehler nicht erkannt: {expected}')


def main():
    with TemporaryDirectory(prefix='ex079-') as temp:
        root = Path(temp)
        source, net, report = (root / n for n in ('quelle.txt', 'netzliste.txt', 'bericht.json'))
        source.write_bytes(b'fictional teaching source, revision A\n')
        net.write_bytes(b'fictional netlist A; not an EDA artifact\n')
        report.write_text(json.dumps({'netzliste_sha256': digest(net),
                                     'kind': 'fictional teaching report'},
                                    sort_keys=True) + '\n', encoding='utf-8')
        approved = {p.name: digest(p) for p in (source, net, report)}
        verify(root, approved)
        verify(root, approved)  # same exact bytes: same result
        net.write_bytes(b'fictional netlist B; not an EDA artifact\n')
        expect_error(root, approved, 'artefaktidentitaet: netzliste.txt')
        # Separate the two checks: allow the new net bytes in a hypothetical
        # comparison record, but keep the old report unchanged.
        updated_net_only = dict(approved, **{'netzliste.txt': digest(net)})
        expect_error(root, updated_net_only, 'bericht_netlist_veraltet')
        # A rewritten report can bind the new net but is not the approved report.
        report.write_text(json.dumps({'netzliste_sha256': digest(net),
                                     'kind': 'fictional teaching report'},
                                    sort_keys=True) + '\n', encoding='utf-8')
        expect_error(root, updated_net_only, 'artefaktidentitaet: bericht.json')
        # The test has no external trusted source; update is illustrative only.
        updated_both = dict(updated_net_only, **{'bericht.json': digest(report)})
        verify(root, updated_both)
    print('EX-079: unveränderte Bytes bestätigt; 3 gezielte Fehlfälle erkannt')
    print('Temporärdateien entfernt; keine EDA- oder Authentizitätsprüfung')


if __name__ == '__main__':
    main()
