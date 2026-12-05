# EX-008: Zustandsautomat – unabhängige Sollspur

Die Aufgabensteuerung verarbeitet höchstens eine Transaktion zugleich. `ready` ist genau im Zustand IDLE 1, `valid` genau in DONE 1; in BUSY und bei der ungültigen binären Kodierung 11 sind beide Ausgänge 0. Die Ausgänge beziehen sich auf den stabilen aktuellen Zustand. `req` wird nur im Zustand IDLE, `finish` nur in BUSY und `ack` nur in DONE berücksichtigt. Bei Reset 1 wird an der steigenden Flanke IDLE gewählt. Ohne Reset wird 11 an der nächsten steigenden Flanke zu IDLE zurückgeführt, unabhängig von req, finish und ack. Die Eingänge sind binär und an der Flanke stabil; für X/Z und gleichzeitig wechselnde Eingänge ist kein Ergebnis festgelegt.

Binärkodierung IDLE=00, BUSY=01, DONE=10, ungültig=11. Eine Anfrage wird an einer Flanke mit reset=0, IDLE und req=1 angenommen. Ein Abschluss wird an einer Flanke mit reset=0, BUSY und finish=1 registriert. Die Antwort wird an einer Flanke mit reset=0, DONE und ack=1 angenommen. Bei reset=1 erfolgen keine dieser Annahmen, selbst wenn ready oder valid vor der Flanke noch 1 ist; der synchrone Reset hat Vorrang. Jedes dieser Ereignisse benötigt den zugehörigen Zustand vor der Flanke; ack bei BUSY+finish=1 konsumiert nicht den später erst erreichten DONE-Zustand.

Ausgangszustand vor Flanke 1 sei IDLE. Eingaben, die laut Vertrag für den aktuellen Zustand irrelevant sind, erscheinen in der Spur explizit, um Prioritäten zu verdeutlichen.

| Flanke | vorher | reset | req | finish | ack | nachher | ready, valid nachher |
| ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 | IDLE | 0 | 1 | 0 | 0 | BUSY | 0, 0 |
| 2 | BUSY | 0 | 0 | 0 | 0 | BUSY | 0, 0 |
| 3 | BUSY | 0 | 0 | 1 | 1 | DONE | 0, 1 |
| 4 | DONE | 0 | 0 | 0 | 0 | DONE | 0, 1 |
| 5 | DONE | 0 | 1 | 0 | 1 | IDLE | 1, 0 |
| 6 | IDLE | 0 | 0 | 0 | 0 | IDLE | 1, 0 |

Flanke 3 widerlegt eine fälschliche Direktverarbeitung von `ack` in BUSY: Richtig folgt DONE, nicht IDLE. Bei Flanke 5 wird `req` ignoriert; eine neue Anfrage kann erst an einer späteren Flanke im Zustand IDLE angenommen werden. Hält ein Sender `req=1` nach einer angenommenen Anfrage bis zu diesem späteren Zeitpunkt, entsteht nach dem Vertrag eine weitere Transaktion. Ein Sender muss sein Request-Signal gemäß dem Schnittstellenprotokoll aktualisieren, damit unerwünschte Wiederholungen vermieden werden.

Zusätzliche getrennte Grenzfälle: Aus BUSY mit reset=1 und finish=1 folgt IDLE; aus 11 mit reset=0 und beliebigen binären Eingaben folgt IDLE; bei Zustand 11 sind vor der Flanke ready=0 und valid=0. Reset unterbricht eine laufende Transaktion. Die Schnittstelle muss dem Partner den Abbruch über ein gemeinsam vereinbartes Resetprotokoll oder einen gesonderten Kanal mitteilen; EX-008 definiert keinen solchen Kanal. Eine Wiederholung muss ein äußerer Vertrag regeln. Aus IDLE mit reset=1, req=1 folgt IDLE ohne Annahme, obwohl ready vor der Flanke 1 ist; aus DONE mit reset=1, ack=1 folgt IDLE ohne Ergebnisannahme, obwohl valid vorher 1 ist. Dies sind unabhängige Sollwerte, keine ausgeführte Simulation. Der Pseudocode ist nicht ausführbar, keine C#-HDL-API und kein Synthese- oder Timingnachweis. Konkrete API/Beobachtungsphase, X/Z und physischer Schutz vor Fehlern sind gesondert zu spezifizieren.

`python3 pruefung.py` prüft ein separates Hostreferenzmodell für alle 64 binären Kombinationen aus Kodierung und Eingaben gegen die explizite Übergangs- und Ausgabetabelle. `python3 pruefung.py --inject-fault` behandelt ein gleichzeitiges `finish` und `ack` in BUSY absichtlich falsch; der Vergleich muss den Fehler mit Exitcode 1 melden. Die Ausgänge der Prüfung beziehen sich auf den Zustand vor der Flanke. Der Hostcheck führt den Pseudocode nicht aus und belegt keine C#-HDL-Simulation oder Synthese.
