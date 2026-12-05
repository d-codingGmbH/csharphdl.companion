# EX-007: Unabhängige Sollspur des Modulo-6-Zählers

EX-007 ist nicht ausführbarer Pseudocode und keine C#-HDL-API. Der Zustand ist ein drei Bit breites unsigned Muster, die regulären Werte sind 0 bis 5. Bei jeder steigenden Flanke sind Reset und Enable binär und stabil. Reset ist synchron, aktiv bei 1 und hat höchste Priorität. Ohne Reset werden die ungültigen Binärzustände 6 und 7 unabhängig vom Enable zu 0 zurückgeführt. Für 0 bis 5 bei Enable 0 bleibt der Zustand erhalten; bei Enable 1 zählt er hoch und 5 wird zu 0. X/Z und die tatsächlichen Simulatorphasen sind nicht definiert.

Unabhängig vom Listing: Eine vollständige Runde bei aktiviertem Zählen ist 0 → 1 → 2 → 3 → 4 → 5 → 0. Halten und Reset verändern diese Regeln entsprechend der Priorität. Beginnend bei 4 vor Flanke 1 lautet die Sollspur:

| Flanke | alter Zustand | reset | enable | nächster Zustand | Begründung |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | 100 (4) | 0 | 1 | 101 (5) | Zählen |
| 2 | 101 (5) | 0 | 1 | 000 (0) | Modulo-6-Rücksprung |
| 3 | 000 (0) | 0 | 0 | 000 (0) | Halten |
| 4 | 000 (0) | 0 | 1 | 001 (1) | Zählen |
| 5 | 001 (1) | 1 | 1 | 000 (0) | Reset vor Enable |

Unabhängige Grenzfälle: `count=110, reset=0, enable=0` → `000`; `count=111, reset=0, enable=1` → `000`; `count=101, reset=0, enable=0` → `101`. Den Fehler „Enable hat Vorrang vor Reset“ unterscheidet Flanke 5: Der fehlerhafte nächste Wert wäre `010` statt `000`.

Dies sind hergeleitete Sollwerte, keine simulierten oder synthetisierten Ergebnisse. Eine spätere Ausführung muss Syntax, Zeit- und Beobachtungsphase (O01/O03), Version, Ausgangszustand, Stimulus und tatsächliche Beobachtungen dokumentieren. Ein gleichzeitig zur Flanke wechselnder Eingang einschließlich Reset ist nicht abgedeckt. Der Sollzustand 0 bei Reset ist keine Aussage über das physische Einschaltverhalten.

`python3 pruefung.py` prüft ein separates Hostreferenzmodell gegen explizite Erwartungen für alle 32 binären Kombinationen aus Zustand, Reset und Enable. `python3 pruefung.py --inject-fault` vertauscht absichtlich die Resetpriorität und muss den Fehler mit Exitcode 1 melden. Der Hostcheck führt den Pseudocode nicht aus und ist weder eine C#-HDL-Simulation noch ein Synthese- oder Timingnachweis.
