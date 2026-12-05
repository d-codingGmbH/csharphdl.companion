# EX-010: Ein ausdrücklich vereinbarter Lehrscheduler

Das Listing ist nicht ausführbarer Pseudocode und definiert kein Verhalten eines C#-HDL-Werkzeugs. Wir vereinbaren binäre Zustände `a`, `b`, `y`, anfänglich `0,0,0`, und eine kombinatorische Funktion `y = a XOR b`. An jeder steigenden Flanke werden die nächsten Registerwerte als `a'=1` und `b'=altes a` bestimmt. Delta 0 zeigt alte Werte, Delta 1 die gleichzeitig aktualisierten Register und das noch alte `y`; Delta 2 zeigt das danach aktualisierte `y`. Die Folge dieser Phasen ist eine didaktische Festlegung für dieses Beispiel, keine Aussage über konkrete Scheduler oder deren Beobachtungspunkte.

| Zeit | Delta | a | b | y | Bedeutung |
| ---: | ---: | ---: | ---: | ---: | --- |
| 10 | 0 | 0 | 0 | 0 | vor der Registeraktualisierung |
| 10 | 1 | 1 | 0 | 0 | Register neu, Ausgang alt |
| 10 | 2 | 1 | 0 | 1 | kombinatorisch stabil |
| 20 | 0 | 1 | 0 | 1 | vor der Registeraktualisierung |
| 20 | 1 | 1 | 1 | 1 | Register neu, Ausgang alt |
| 20 | 2 | 1 | 1 | 0 | kombinatorisch stabil |

Die Sollwerte sind aus den oben definierten Regeln von Hand hergeleitet. Eine frühe Beobachtung bei Delta 1 an Zeit 10 meldet `y=0`, obwohl der vereinbarte stabile Wert `y=1` ist. `python3 pruefung.py` prüft ein gesondertes Python-Hostmodell gegen diese expliziten Sollwerte; `python3 pruefung.py --inject-fault` muss die vorschnelle Beobachtung erkennen und mit Exitcode 1 enden. Kein Test führt das Listing oder C# HDL aus. Initialisierung, Zeitauflösung, mehrere Treiber, Mehrwertlogik und Beobachtungspunkte eines realen Produkts müssen dem jeweiligen Werkzeugprofil entnommen und dort geprüft werden.
