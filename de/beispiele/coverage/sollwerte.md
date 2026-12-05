# EX-012: Eigenschaften und ausgewählte Coverage für LP-01

`eigenschaften.pseudo` beschreibt Beispiele für Eigenschaften und Coverage; es ist nicht ausführbar und keine C#-HDL-Syntax. `pruefung.py` modelliert ausschließlich das binäre LP-01-Verhalten in gewöhnlichem Python und zählt gewählte Eigenschaften und Bins. Es führt weder Pseudocode noch C# HDL aus und ist kein HDL-Simulator, formaler Beweis, Synthese- oder Hardwaretest.

## Festgelegter Ausschnitt

Grundlage ist `../lehrprojekt/konzept.md`: `pending` kennzeichnet einen belegten Eintrag; die Ausgabe ist nur dann gültig. Beide Transferbedingungen sind mit `reset=0` verknüpft; Reset an einer steigenden Flanke hat Vorrang, leert den Eintrag und bricht ihn ab. `in_ready = !pending || out_ready`. Ein akzeptierter Eingang erzeugt nach der Flanke das acht Bit breite Komplement. Eingaben sind an jeder betrachteten Flanke stabil; ein angebotenes Wort wird während des Stalls bis zur Annahme gehalten, sofern Reset nicht abbricht. Die Anfangswerte `pending=1`, `data=A5` sind hier für Test und Beobachtung vorgegeben, keine Aussage über physisches Einschalten.

Die beiden ausgewählten Eigenschaften lauten:

- **P-RESET:** Wenn an einer betrachteten aktiven Flanke `reset=1` gilt, ist `pending` nach deren Zustandsupdate 0. Die Eigenschaft prüft allein das Löschen der Gültigkeit; Transferzählung und koordinierten Abbruch prüft dieses Prädikat nicht.
- **P-STALL:** Wenn vor einer betrachteten Flanke `reset=0`, `pending=1` und `out_ready=0` gelten, bleiben nach dem Zustandsupdate dieser Flanke `pending=1` und das gültige Datenwort unverändert. Bei Reset auf dieser Flanke wird P-STALL nicht ausgelöst, da Reset Vorrang hat. Das Danach bezeichnet einen vereinbarten stabilen Bezugspunkt, keine konkrete C#-HDL-Schedulerphase. Soll ein anderes Testformat erst **nach** einer weiteren Flanke prüfen, muss es Reset und sonstige Ereignisse dieser weiteren Flanke zusätzlich berücksichtigen.

Erfasste Aktivierungen stehen getrennt von der Zahl erfüllter Prüfungen. Ein Lauf ohne Reset- oder Stallflanke hat die betreffende Eigenschaft nicht überprüft; eine Implikation mit nie erfüllter Voraussetzung kann formal dennoch wahr sein (*vacuous pass*). Drei erfüllte konkrete Prüfungen bedeuten keinen universellen Beweis.

## Sechs ausgewählte Übergangs-Bins

Für jede binäre Flanke zählt genau ein Bin. Die Reihenfolge ist Teil der Definition: Reset hat Vorrang. Andernfalls unterscheiden die Bedingungen `pending`, `out_ready` und `in_valid` die Fälle. Eingabewort, Ausgangswort und genaue Anzahl aufeinanderfolgender Stalls sind keine eigenen Bins. Bei leerem Puffer hängt die Unterscheidung von `in_valid` ab; bei vollem und blockiertem Puffer ist `in_valid` für das gewählte Bin irrelevant. Der Nenner ist **sechs definierte Bins**, nicht die Menge aller möglichen Datenwerte, Kombinationen oder Testfälle.

| Bin | Bedingung vor der Flanke | Sollzählung |
| --- | --- | ---: |
| reset | reset=1, weitere Werte beliebig | 1 |
| empty_idle | reset=0, pending=0, in_valid=0 | 1 |
| fill | reset=0, pending=0, in_valid=1 | 1 |
| stall | reset=0, pending=1, out_ready=0 | 2 |
| replace | reset=0, pending=1, out_ready=1, in_valid=1 | 1 |
| drain | reset=0, pending=1, out_ready=1, in_valid=0 | 1 |

Die erwartete Abdeckung ist `6/6 = 100 %` dieser gewählten Bins; die sieben Flanken sind die Summe ihrer Trefferzahlen. Dieser Prozentsatz beschreibt weder alle möglichen Werte noch alle Resetlagen, Sequenzen, Eigenschaften oder Implementierungsfehler.

| Flanke | reset | in_valid / in_data | out_ready | pending / data vor Flanke | Bin | pending / data danach |
| ---: | ---: | --- | ---: | --- | --- | --- |
| 0 | 1 | 1 / 80 | 1 | 1 / A5 | reset | 0 / ungültig |
| 1 | 0 | 1 / 12 | 0 | 0 / ungültig | fill | 1 / ED |
| 2 | 0 | 1 / 34 | 0 | 1 / ED | stall | 1 / ED |
| 3 | 0 | 1 / 34 | 0 | 1 / ED | stall | 1 / ED |
| 4 | 0 | 1 / 34 | 1 | 1 / ED | replace | 1 / CB |
| 5 | 0 | 0 / 00 | 1 | 1 / CB | drain | 0 / ungültig |
| 6 | 0 | 0 / 00 | 0 | 0 / ungültig | empty_idle | 0 / ungültig |

`12 XOR FF = ED` und `34 XOR FF = CB` ergeben die unabhängigen Sollwerte. Bei Flanke 0 wird der vorherige Eintrag abgebrochen, kein Transfer gezählt. Flanke 4 gibt das alte ED aus und nimmt gleichzeitig 34 an. P-RESET wird einmal, P-STALL zweimal aktiviert; im Normalfall bestehen alle drei Einzelprüfungen.

## Ausführung und demonstrierte Grenzen

Voraussetzung: Python 3.9 oder neuer. Aus dem Buchprojekt:

```sh
python3 beispiele/coverage/pruefung.py
python3 beispiele/coverage/pruefung.py --inject-fault stall
python3 beispiele/coverage/pruefung.py --inject-fault data
python3 beispiele/coverage/pruefung.py --demonstrate-gap
```

Der Normalfall meldet `PASS: 6/6 bins` sowie die sechs Trefferzahlen und `3/3 property checks`; Exitcode 0. `--inject-fault stall` überschreibt bei Rückstau das alte ED mit CB; P-STALL meldet an Flanke 2 den Fehler und endet mit Exitcode 1. `--inject-fault data` verwendet das unveränderte Eingangswort statt seines Komplements; der getrennte Wertsollvergleich erkennt an Flanke 1 `12` statt `ED` und endet mit Exitcode 1.

`--demonstrate-gap` verwendet denselben Datenfehler und zählt zunächst **nur die beiden genannten Eigenschaften und die sechs Bins**. Alle 6 Bins werden getroffen und alle 3 aktivierten Prüfungen bestanden. Danach zeigt der separat ausgeführte Wertsollvergleich den Gegenfall `expected ED, observed 12`. Der gesamte Demonstrationslauf endet mit Exitcode 0, weil er den erwarteten Nachweismangel erfolgreich aufzeigt; das ist kein bestandenes Funktionsergebnis der fehlerhaften Implementierung. Eine tatsächliche HDL-Verifikation benötigt eigene ausgeführte Tests und einen definierten Zeit- und Beobachtungsvertrag.
