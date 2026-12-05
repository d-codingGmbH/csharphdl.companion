# EX-009: Typische RTL-Fehler – Sollwerte und Hostprüfung

`breite.pseudo` und `puffer.pseudo` sind sprachneutrale, **nicht ausführbare** Beispiele; sie definieren keine C#-HDL-API. Sie illustrieren unabhängige Entwurfsverträge und bewusst fehlerhafte Alternativen. `pruefung.py` führt weder diese Dateien noch HDL aus, sondern überprüft getrennte gewöhnliche Python-Hostmodelle.

## A: Parametrisierte Inversion

Der Beispielvertrag erlaubt `W=1..32` und binäre Wörter `0 ≤ x < 2^W`. Der gewünschte Wert ist `2^W − 1 − x` und muss in W Bits darstellbar sein. Konkrete Parameterdiagnosen und Sprachoperatoren sind nicht vorgegeben. Eine feste Maske `FF` funktioniert für W=8, aber nicht allgemein:

| W | x | Soll | feste Maske FF |
| ---: | --- | --- | --- |
| 1 | 0 | 1 | FF, außerhalb eines Bits, wenn nicht abgeschnitten |
| 8 | 12 | ED | ED, der Fehler bleibt hier verborgen |
| 12 | 012 | FED | 0ED |

Alle Zahlen in der Tabelle sind hexadezimale Bitmuster, W ist dezimal. Für W=1 kann eine explizite anschließende Trunkierung den angeführten Fehlerfall verdecken, für W=12 fehlen aber weiterhin invertierte höhere Bits. Diese Beispiele treffen keine Aussage über implizite Produktkonversionen.

## B: LP-01 und drei unterschiedliche Fehler

Vor jeder gesonderten Flanke ist `pending=1`, das gültige Ausgangswort `ED`, `in_valid=1` und das angebotene Eingabewort `34`. Signale und Daten sind binär und an der Flanke stabil. Die Sollwerte folgen aus `konzept.md` im Lehrprojekt:

| Fall | reset | out_ready | Eingabe-/Ausgangstransfer | Zustand nachher | Fehler, der unterschieden wird |
| --- | ---: | ---: | --- | --- | --- |
| Stall | 0 | 0 | 0 / 0 | gültig, ED | Überschreiben mit CB ohne Annahme |
| Reset | 1 | 1 | 0 / 0 | leer, Datenregister hält ED | fälschliches Zählen von Transfers |
| Austausch | 0 | 1 | 1 / 1, Ausgang ED | gültig, CB | Löschen des neu angenommenen Eintrags |

Bei Reset hat der Vertrag gegenüber sichtbaren Ready-/Valid-Werten Vorrang und die Umgebung benötigt ein abgestimmtes Abbruchprotokoll. Bei leerem Eintrag erfolgt kein kombinatorisches Durchreichen. Stalls und Latenz dürfen nicht mit physischem Timingabschluss verwechselt werden.

## Ausführung

Aus diesem Verzeichnis mit Python 3:

```sh
python3 pruefung.py
python3 pruefung.py --inject-fault width
python3 pruefung.py --inject-fault stall
python3 pruefung.py --inject-fault reset
python3 pruefung.py --inject-fault replace
```

Der erste Aufruf muss mit Exitcode 0 und `PASS` enden. Er prüft alle Eingaben für W=1..16, Grenzwerte für W=17, 24 und 32, die Ablehnung von W=0 und 33, 144 Pufferübergänge und die Erkennbarkeit aller vier Fehler. Jeder `--inject-fault`-Aufruf meldet `FAIL` und endet mit Exitcode 1. Der Test ist ein Vergleich eines Hostmodells mit mathematisch hergeleiteten Erwartungen beziehungsweise einem gesonderten Eintragswarteschlangenmodell. Die breite Vollständigkeit gilt nur für W=1..16; größere W werden nur an ausgewählten Grenzen geprüft. Sie belegt keine Ausführung der Pseudocodequellen und weder HDL-Verhalten noch Synthese, Timing, X/Z-Semantik oder physische Zuverlässigkeit. Beobachtungsphase, Operatorregeln und Werkzeugprofile bleiben für die spätere C#-HDL-Umsetzung offen.
