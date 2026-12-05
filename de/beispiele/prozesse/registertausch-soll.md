# EX-005: unabhängige Sollwerte und Grenzen

Dieses binäre Beispiel definiert eine steigende aktive Taktflanke und einen synchronen, aktiven Reset mit Vorrang vor Enable. An der betrachteten aktiven Flanke werden alle rechten Werte aus dem alten Zustand bestimmt; die nächsten Zustände werden gemeinsam sichtbar. Eingaben sind an den betrachteten Flanken stabil. Die Tabelle ist aus diesen Anforderungen hergeleitet, kein Simulatorlauf und keine C#-HDL-Syntax. Ein ausführbarer Test muss den freigegebenen API-, Wert- und Zeitvertrag sowie die stabile Beobachtungsphase konkret angeben.

| Flanke | Zustand vorher `(a,b)` | reset | enable | Zustand nachher `(a,b)` | Begründung |
| --- | --- | --- | --- | --- | --- |
| 1 | (0,1) | 0 | 1 | (1,0) | beide neuen Werte aus altem Zustand |
| 2 | (1,0) | 0 | 0 | (1,0) | halten |
| 3 | (1,0) | 1 | 1 | (0,0) | Reset hat Vorrang |
| 4 | (0,0) | 0 | 1 | (0,0) | Tausch gleicher Werte |

Fehlerfall: Eine falsche, sofort sichtbare nacheinander erfolgende Überschreibung mit `a := b; b := a` führt für den ersten Fall zu `(1,1)` statt zum Soll `(1,0)`. Ein Test nur mit gleichen Anfangsbits oder nur nach einem Reset kann diesen Fehler verdecken. Die genaue Terminierung oder Beobachtungsphase ist mit O03 nicht entschieden. Gleichzeitig zur Taktflanke wechselnder Reset und Mehrwertfälle sind hier nicht spezifiziert. Weder P03 noch P04 ist als Werkzeugnachweis ausgeführt.
