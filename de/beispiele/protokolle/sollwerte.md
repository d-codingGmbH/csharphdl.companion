# EX-029: Ready/Valid-Vertrag und Protokollmonitore

EX-029 prüft eine endliche, binäre Hostmodellspur für den Eintrags-Puffer von LP-01. `ablauf.pseudo` ist nicht ausführbarer Pseudocode; `pruefe.py` ist ein separates digitales Python-Modell mit Scoreboard und Assertions. Weder das Pseudocode-Listing noch eine C#-HDL-Implementierung wird ausgeführt. Ein bestandener Lauf belegt nur die vorgegebenen Schritte des Hostmodells und keine HDL-, Hardware- oder unbeschränkte Formalprüfung.

## Vertrag und Beobachtung

Es gibt einen gemeinsamen Takt mit aktiver steigender Flanke, synchrone Resetpriorität und binäre, vor der Flanke stabile Signale. Vor der Flanke gilt `out_valid = pending`, `out_data = data` und `in_ready = !pending || out_ready`. `out_data` ist nur bei `out_valid=1` gültig. Ein Transfer zählt nur bei `reset=0` und gleichzeitigem `valid=ready=1`. Eingabedaten sind acht Bit breit; das Ergebnis ist die bitweise Inversion `in_data XOR FF` innerhalb dieser acht Bit. Der Puffer startet in diesem Beispiel leer; dies ist keine Einschaltgarantie für Hardware.

Ein voller Puffer hält bei `out_ready=0` sein gültiges Ausgangsdatum. Auch der Sender hält eine gültige, nicht angenommene Eingabe bis zur Annahme stabil, solange kein koordinierter Reset erfolgt. Bei gleichzeitigem Ausgangs- und Eingangstransfer wird das **alte** Ausgangswort übertragen und das Ergebnis der neuen Eingabe im Puffer abgelegt. Ein zuvor leerer Puffer reicht eine neu angenommene Eingabe an derselben Flanke nicht durch. Reset leert den Puffer und bricht seinen wartenden Eintrag ab; trotz sichtbarer `valid`- und `ready`-Signale findet an dieser Flanke kein Transfer statt. Die Partner müssen den Reset und verworfene ausstehende Eingaben gemeinsam nach ihrem Systemvertrag behandeln.

Die Tabelle bezeichnet Signalwerte und Transferentscheidungen **vor** der jeweiligen Flanke sowie den belegten Zustand **nach** der Flanke. Die Berechnung ist eine ideale Zustandsfolge; konkrete Simulatorregionen, Setup-/Hold-Zeiten, asynchrone Resetfreigabe und Mehrwertlogik sind nicht modelliert.

## Unabhängige Sollspur

Alle Datenwerte sind hexadezimal; `--` bedeutet ungültiger Ausgang. `I` und `O` zählen jeweils tatsächlich stattfindende Ein- und Ausgangstransfers, nicht bloß sichtbare Signalpegel.

| Flanke | Reset | in_valid / in_data | out_ready | in_ready | out_valid / out_data | I / O | pending nach Flanke |
| ---: | ---: | --- | ---: | ---: | --- | --- | ---: |
| 0 | 1 | 1 / 10 | 1 | 1 | 0 / -- | 0 / 0 | 0 |
| 1 | 0 | 1 / 12 | 0 | 1 | 0 / -- | 1 / 0 | 1 |
| 2 | 0 | 1 / 34 | 0 | 0 | 1 / ED | 0 / 0 | 1 |
| 3 | 0 | 1 / 34 | 0 | 0 | 1 / ED | 0 / 0 | 1 |
| 4 | 0 | 1 / 34 | 0 | 0 | 1 / ED | 0 / 0 | 1 |
| 5 | 0 | 1 / 34 | 1 | 1 | 1 / ED | 1 / 1 | 1 |
| 6 | 0 | 0 / 00 | 0 | 0 | 1 / CB | 0 / 0 | 1 |
| 7 | 1 | 1 / 56 | 1 | 1 | 1 / CB | 0 / 0 | 0 |
| 8 | 0 | 1 / 78 | 1 | 1 | 0 / -- | 1 / 0 | 1 |
| 9 | 0 | 0 / 00 | 1 | 1 | 1 / 87 | 0 / 1 | 0 |

Die akzeptierten Eingaben sind `[12, 34, 78]`, die ausgegebenen Ergebnisse `[ED, 87]`; das bereits angenommene Ergebnis `CB` wird an Flanke 7 abgebrochen. `56` wird wegen Reset nicht angenommen. An Flanke 7 sind sogar beide Signalpaare gleichzeitig sichtbar aktiv. Flanke 8 zeigt zudem, dass die neue Eingabe nicht sofort ausgegeben wird.

## Prüfen und gezielt Fehler auslösen

Python 3 mit aktivierten Assertions verwenden; Optimierung mit `python3 -O` wird ausdrücklich zurückgewiesen. Im Buchverzeichnis:

```sh
python3 beispiele/protokolle/pruefe.py
python3 beispiele/protokolle/pruefe.py --defekt stall
python3 beispiele/protokolle/pruefe.py --defekt reset
python3 beispiele/protokolle/pruefe.py --defekt austausch
```

Der Normallauf endet mit `PASS: EX-029 trace, monitors and scoreboard; host model only` und Exitcode 0. Das Scoreboard führt unabhängig eine Warteschlange der angenommenen, noch nicht ausgegebenen Ergebnisse. Assertions kontrollieren die gehaltene Sendereingabe und den stabilen blockierten Ausgang, die Transferentscheidung, Reihenfolge und Kapazität sowie das Leeren und die Transferunterdrückung bei Reset. Zusätzlich wird die vollständige zuvor festgelegte Tabelle verglichen. Die drei Optionen verändern ausschließlich das Modell im Arbeitsspeicher:

| Mutation | Erwartete erste Diagnose | Exitcode |
| --- | --- | ---: |
| `stall` | `edge 3: output changed while stalled` | 1 |
| `reset` | `edge 0: transfer during reset` | 1 |
| `austausch` | `edge 5: lost or duplicated transaction` | 1 |

Der Resetfehler wird bereits bei Flanke 0 entdeckt; die korrekte Tabelle prüft zusätzlich die Resetflanke 7 mit vollem Puffer und zwei sichtbaren Signalpaaren. Das Programm stoppt beim ersten Assertionsfehler. Ein unzulässiges Argument oder deaktivierte Assertions ergeben Exitcode 2.

Aus dauerhaftem `out_ready=0` folgt kein Fortschritt. Eine Liveness-Aussage über spätere Auslieferung benötigt eine ausdrücklich vereinbarte Fairness- oder Bereitschaftsannahme und den Ausschluss eines zwischenzeitlichen Resetabbruchs. Die endliche Spur beweist keine Fairness, keine Abwesenheit aller Duplikate über beliebige Folgen, keine Metastabilität und keine zeitliche oder physische Implementierung. Ein konkreter EDA-Nachweis benötigt eigene Stimuli, Beobachtungsphasen, Werkzeug- und Zielprofile sowie ausgeführte Prüfungen.
