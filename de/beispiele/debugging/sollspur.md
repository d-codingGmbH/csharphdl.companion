# EX-013: Rückstau mit einer selbst definierten Hostspur untersuchen

`diagnose.pseudo` ist ein nicht ausführbarer, sprachneutraler Diagnoseplan. `pruefung.py` führt ein getrenntes Python-Hostmodell aus und schreibt eine selbst definierte Texttabelle. Diese Tabelle ist keine aus einem C#-HDL-Simulator aufgezeichnete Wellenform. `--inject-fault` aktiviert gezielt eine fehlerhafte Modellvariante; ohne diese Option läuft die korrigierte Variante. Beide werden anhand derselben unabhängig hergeleiteten Sollspur verglichen.

## Annahmen und unabhängige Erwartung

Der Vertrag `../lehrprojekt/konzept.md` gilt: Daten sind acht Bit breit und binär, der Reset ist synchron und aktiv bei 1, und eine Flanke zählt einen Transfer nur bei `reset=0` sowie gültigem und bereitem jeweiligen Port. `in_ready = !pending || out_ready` und `out_valid = pending`. Ein angenommener Wert wird komplementiert; ein bei Rückstau gültiger Ausgang muss erhalten bleiben. Simultaner Ausgangs- und Eingangstransfer gibt zuerst den **alten Transaktionswert** aus und speichert danach das Ergebnis der neuen Eingabe. Diese fachliche Zuordnung schreibt keine Prozessreihenfolge vor. Reset bricht einen ausstehenden Eintrag koordiniert ab.

Die Spur beginnt mit ausdrücklich vorgegebenem `pending=1`, `data=A5`; das ist keine Einschaltgarantie. Alle Eingaben gelten vor ihrer jeweiligen Flanke als stabil. Während des Stalls bleibt das gültig angebotene `34` bis zu seiner Annahme bei Flanke 4 unverändert. Der Reset an Flanke 0 bricht das alte `A5` und das dort gleichzeitig angebotene `80` ab, ohne Transfers zu zählen. `—` bezeichnet einen nicht gültigen Datenwert oder einen nicht erfolgten Ausgangstransfer.

| Flanke | Reset | in_valid / in_data | out_ready | in_ready / out_valid / out_data vor Flanke | Eingabe angenommen | Ausgang übertragen | pending / gültiges data danach |
| ---: | ---: | --- | ---: | --- | ---: | --- | --- |
| 0 | 1 | 1 / 80 | 1 | 1 / 1 / A5 | 0 | — | 0 / — |
| 1 | 0 | 1 / 12 | 0 | 1 / 0 / — | 1 | — | 1 / ED |
| 2 | 0 | 1 / 34 | 0 | 0 / 1 / ED | 0 | — | 1 / ED |
| 3 | 0 | 1 / 34 | 0 | 0 / 1 / ED | 0 | — | 1 / ED |
| 4 | 0 | 1 / 34 | 1 | 1 / 1 / ED | 1 | ED | 1 / CB |
| 5 | 0 | 0 / 00 | 1 | 1 / 1 / CB | 0 | CB | 0 / — |

Die Sollwerte entstehen unabhängig aus `12 XOR FF = ED` und `34 XOR FF = CB`. Am Eingang werden `12` und `34` angenommen; der Ausgang überträgt in dieser Reihenfolge `ED` und `CB`. Der ungültige Datenregisterinhalt nach Flanke 0 oder 5 wird hier nicht verglichen. Eine explizite Beobachtung nach einer Aktualisierung ist ein Bezugspunkt dieses Hostmodells und keine Aussage über einen konkreten C#-HDL-Scheduler.

## Tatsächlich reproduzierbare Abweichung und Diagnose

Das gezielt fehlerhafte Hostmodell überschreibt bei `pending=1`, `out_ready=0`, `in_valid=1` das Datenregister mit dem komplementierten Eingang, obwohl `in_ready=0` und damit keine Eingabe angenommen wird. Die erste Abweichung liegt **nach Flanke 2**: Statt gültigem `ED` steht gültiges `CB`. Vor Flanke 3 ist folglich `out_data=CB` statt `ED` sichtbar. An Flanke 4 wird `CB` statt des erwarteten `ED` übertragen; das gerade akzeptierte `34` erzeugt erneut `CB`, das an Flanke 5 ausgegeben wird. Die falsche Ausgabefolge lautet `CB, CB`.

Ein Blick allein auf Flanke 5 könnte den Fehler übersehen, da dort `CB` korrekt erscheint. Zum Eingrenzen sind mindestens Reset, beide Valid-/Ready-Paare, Eingangsdaten, gültige Ausgangsdaten, Transfers und vor-/nachflankiger Zustand nötig. Erst `in_valid=1`, `in_ready=0` und gleichzeitig wechselnde gespeicherte Daten zeigen hier die konkrete Verletzung der Halteanforderung. Ein Wellenformanzeiger könnte für einen tatsächlichen Simulator später gleichartige Beobachtungen darstellen; Aufzeichnung, beobachtete Phasen und Werkzeugprofil müssten dann gesondert dokumentiert werden.

Die korrigierte Hostvariante behält `pending` und `data` bei einem Stall, lädt nur bei angenommener Eingabe und leert den Eintrag bei Reset oder einem Ausgangstransfer ohne Ersatz. Ein erneuter Lauf prüft dieselbe Spur; er belegt die Korrektur nur für dieses Hostmodell und diese Fälle.

## Ausführung und Spalten

Voraussetzung: Python 3.9 oder neuer. Aus dem Buchprojekt:

```sh
python3 beispiele/debugging/pruefung.py
python3 beispiele/debugging/pruefung.py --inject-fault
```

Der normale Lauf gibt sechs Zeilen und `PASS: 6 expected edges; corrected Python host model only` aus und endet mit Exitcode 0. Der Fehlerlauf zeigt alle sechs Zeilen, meldet `FAIL: earliest difference edge 2` mit Soll- und Ist-Objekten und endet mit Exitcode 1. Der erste gemeldete Unterschied ist der Nachzustand von Flanke 2; die späteren Zeilen bleiben für die Diagnose sichtbar.

In der Ausgabe bedeutet `rst` Reset, `iv` Eingang gültig, `data` angebotenes Eingangswort, `or` Ausgang bereit (`out_ready`), `ir` Eingang bereit (`in_ready`), `ov` Ausgang gültig, `out` der vorflankige gültige Ausgangswert, `in` eine Eingangsannahme und `delivered` ein übertragener Ausgangswert. `after_valid` und `after_data` beschreiben den gültigen Eintrag nach der Flanke; `--` bedeutet ungültig oder keinen Ausgangstransfer. Die Ausgabe ist eine textuelle Hostspur und kein standardisiertes Waveformformat.

Der Test ist deterministisch, seine sechs binären Flanken sind endlich. Er beweist weder vollständige funktionale Korrektheit noch X/Z-Verhalten, Zeitauflösung eines Simulators, Synthese, Timing, CDC oder Funktion auf Hardware. Eine echte Fehlersuche an C# HDL benötigt unter anderem die tatsächliche Implementierung, einen vereinbarten Beobachtungsvertrag und die ausgeführten Ergebnisse des benannten Werkzeugprofils.
