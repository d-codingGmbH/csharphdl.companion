# EX-011: Selbstprüfende Testumgebung für LP-01

`testbench.pseudo` ist ein sprachneutraler Testplan, keine ausführbare Testbench und keine C#-HDL-Syntax. `pruefung.py` ist ein gewöhnlicher Python-Hostcheck mit zwei getrennten Modellen: Das eine bildet den Eintragspuffer nach; das Scoreboard verwaltet erwartete Transaktionen in einer Eintragswarteschlange. Beide werden mit der unten unabhängig festgelegten Sollspur verglichen. Der Hostcheck führt weder den Pseudocode noch eine C#-HDL-Implementierung oder einen HDL-Simulator aus.

## Voraussetzungen und Sollspur

Es gilt der LP-01-Vertrag in `../lehrprojekt/konzept.md`: ein acht Bit breiter Eingangswert wird bitweise invertiert; `pending` und die Daten ändern sich bei einer gemeinsamen steigenden Flanke. `in_ready = !pending || out_ready`, `out_valid = pending`. Ein Transfer erfolgt ausschließlich bei `reset=0` und `valid=ready=1` **vor** der Flanke. Bei `out_valid=0` ist `out_data` ungültig und wird nicht verglichen. Reset hat Vorrang und bricht einen wartenden Ausgang ab; beide Partner müssen den Abbruchvertrag kennen. Ein neuer Wert kann bei leerem Puffer frühestens an einer späteren Flanke ausgegeben werden. Die Daten werden an den betrachteten Flanken stabil angenommen; `34` bleibt während des Stalls unverändert. Die Beobachtung vor der Flanke und das Ergebnis nach der Zustandsaktualisierung sind fachliche Bezugspunkte, keine festgelegten Simulationsphasen.

Für diese Spur werden vor Flanke 0 ausdrücklich `pending=1`, `data=A5` und ein entsprechender Eintrag im Scoreboard vorausgesetzt. Das ist keine Aussage über Einschaltwerte. Der Reset an Flanke 0 bricht den bereits vorhandenen Eintrag ab und schafft einen bekannten leeren Start. Die Eingangswörter `80` und `56` werden bei Reset nicht angenommen. Hexadezimalwerte sind acht Bit breit; `—` bedeutet kein Transfer, Abbruch oder gültiger Ausgangswert.

| Flanke | reset | in_valid / in_data | out_ready | in_ready / out_valid / out_data vor Flanke | Eingang angenommen | Ausgang zugestellt | Resetabbruch | pending / data nach Flanke |
| ---: | ---: | --- | ---: | --- | --- | --- | --- | --- |
| 0 | 1 | 1 / 80 | 1 | 1 / 1 / A5 | — | — | A5 | 0 / A5 |
| 1 | 0 | 1 / 12 | 0 | 1 / 0 / — | 12 | — | — | 1 / ED |
| 2 | 0 | 1 / 34 | 0 | 0 / 1 / ED | — | — | — | 1 / ED |
| 3 | 0 | 1 / 34 | 0 | 0 / 1 / ED | — | — | — | 1 / ED |
| 4 | 0 | 1 / 34 | 1 | 1 / 1 / ED | 34 | ED | — | 1 / CB |
| 5 | 0 | 0 / 00 | 1 | 1 / 1 / CB | — | CB | — | 0 / CB |
| 6 | 0 | 1 / 00 | 1 | 1 / 0 / — | 00 | — | — | 1 / FF |
| 7 | 0 | 1 / FF | 1 | 1 / 1 / FF | FF | FF | — | 1 / 00 |
| 8 | 1 | 1 / 56 | 1 | 1 / 1 / 00 | — | — | 00 | 0 / 00 |
| 9 | 0 | 1 / A5 | 1 | 1 / 0 / — | A5 | — | — | 1 / 5A |
| 10 | 0 | 0 / 00 | 1 | 1 / 1 / 5A | — | 5A | — | 0 / 5A |
| 11 | 0 | 0 / 00 | 0 | 1 / 0 / — | — | — | — | 0 / 5A |

Die Invertierungen sind `12 XOR FF = ED`, `34 XOR FF = CB`, `00 XOR FF = FF`, `FF XOR FF = 00` und `A5 XOR FF = 5A`. Die auszugebenden Wörter sind somit `ED, CB, FF, 5A` in dieser Reihenfolge; das aus `FF` berechnete `00` wird vor der Zustellung an Flanke 8 abgebrochen. Aus fünf während der Spur angenommenen Eingaben werden vier Ausgaben und ein Abbruch. Hinzu kommt der Abbruch des anfänglich bereits wartenden `A5`: `1 initial + 5 angenommen = 4 zugestellt + 2 abgebrochen + 0 ausstehend`.

Flanken 2 und 3 prüfen Halten bei Rückstau; 4 und 7 prüfen die gleichzeitige Abgabe und Übernahme. Flanke 6 zeigt, dass bei leerem Puffer trotz bereitem Empfänger kein Ergebnis an derselben Flanke durchgereicht wird. Flanken 0 und 8 prüfen Resetvorrang, auch wenn die sichtbaren `ready`- und `valid`-Signale Transfers nahelegen. Die nach Reset erhaltenen Datenregisterwerte bleiben ungültig, solange `pending=0`.

## Hostprüfung und Fehlerfälle

Voraussetzung ist Python 3.9 oder neuer. Aus dem Buchprojekt:

```sh
python3 beispiele/testbench/pruefung.py
python3 beispiele/testbench/pruefung.py --inject-fault stall
python3 beispiele/testbench/pruefung.py --inject-fault reset
python3 beispiele/testbench/pruefung.py --inject-fault replace
python3 beispiele/testbench/pruefung.py --inject-fault fallthrough
```

Der erste Aufruf gibt `PASS: 12 edges; accepted=5 delivered=4 aborted=2; host model only` aus und endet mit Exitcode 0. Jeder der vier Fehleraufrufe gibt einen `FAIL` mit Flankennummer, Ist- und Sollwert aus und endet mit Exitcode 1. Ohne angegebenen Modus wählt `--inject-fault` den Stallfehler. Die Fehler betreffen Überschreiben bei Rückstau, fehlende Transferunterdrückung bei Reset, Verlust bei simultanem Austausch und Durchreichen bei leerem Puffer. Andere Optionen lehnt die Argumentprüfung ab.

Die Vergleiche, Daten und Zähler beziehen sich ausschließlich auf diese binäre Hostspur. Sie sind kein Nachweis für Ausführung des Listings, Simulator-Ereignisreihenfolge, X/Z, Synthese, Timing, CDC oder Hardware. Für einen echten Test müssen unter anderem API, Modell- und Zeitvertrag, Beobachtungsphase, Werkzeugversion sowie die tatsächlichen Ergebnisse dokumentiert werden.
