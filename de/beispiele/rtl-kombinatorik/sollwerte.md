# EX-006: Unabhängige Sollwerte

Die Regeln hier beschreiben ein fachliches, binäres Modell; das zugehörige Listing ist Pseudocode, nicht ausführbar und keine C#-HDL-API. `select` hat zwei Bits, `d0` bis `d3`, `a`, `b`, `y` und `onehot` haben je vier, `sum` fünf Bits. `a` und `b` sind unsigned. Die Positionen von `onehot` werden von Bit 3 links bis Bit 0 rechts geschrieben. X und Z liegen außerhalb dieses Beispiels.

Die Auswahl k ist der unsigned Zahlenwert von `select`. Der Multiplexer soll `dk` ausgeben und der Decoder genau Bit k setzen. Daraus folgt unabhängig vom Listing:

| select | k | y | onehot |
| --- | ---: | --- | --- |
| 00 | 0 | d0 | 0001 |
| 01 | 1 | d1 | 0010 |
| 10 | 2 | d2 | 0100 |
| 11 | 3 | d3 | 1000 |

Für die konkrete Belegung `d0=0011`, `d1=1000`, `d2=0101`, `d3=1110` muss `y` jeweils `0011`, `1000`, `0101`, `1110` sein. Bei zwei gleichen Datenwerten kann ein falscher Auswahlpfad verdeckt bleiben. Die Fälle sind nach der Spezifikation hergeleitete Sollwerte, keine ausgeführte Simulation.

Für die Summe ist die mathematische Addition unsigned und das exakte Ergebnis in fünf Bits gefordert, weil 15 + 15 = 30 und somit fünf Bits benötigt werden:

| a | b | Rechnung | sum |
| --- | --- | --- | --- |
| 0000 | 0000 | 0 + 0 = 0 | 00000 |
| 0110 | 0011 | 6 + 3 = 9 | 01001 |
| 1001 | 0111 | 9 + 7 = 16 | 10000 |
| 1111 | 1111 | 15 + 15 = 30 | 11110 |

Ein Fehler, bei dem nur vier Ergebnisbits erhalten bleiben, ergibt für 9 + 7 `0000` statt des geforderten `10000`. Ein vier Bit breites Ergebnis darf daher nicht ohne zusätzliche Übertragsinformation mit der vollständigen Summe gleichgesetzt werden. Dies zeigt eine Prüfabsicht; weder ein Gerät noch eine spätere Implementierung wurde hier ausgeführt.

Spätere Prüfungen müssen für sämtliche Kombinationen oder bewusst ausgewählte Randfälle konkretes Profil und Version, ausgeführte Quelle, Beobachtungsbedingung und tatsächliches Ergebnis dokumentieren. Die Regeln für API, Werte/Operatoren und Synthesefähigkeit bleiben O01/O02/O04 vorbehalten. X/Z, Glitches und physische Laufzeiten werden durch die Solltabelle nicht abgedeckt.

Der eigenständige Hostcheck `python3 pruefung.py` prüft ein separates binäres Referenzmodell für alle 262.144 Kombinationen aus Auswahl und vier Datenwörtern sowie alle 256 Additionspaare; diese Teilschaltungen werden getrennt über ihre jeweiligen Eingaben geprüft. Ein Bit-für-Bit-Addierer wird gegen die mathematische Summe geprüft. `python3 pruefung.py --inject-fault` schneidet absichtlich den Übertrag ab; der Vergleich für 9 + 7 muss den Fehler melden und mit Exitcode 1 enden. Der Check führt den Pseudocode nicht aus und ist weder eine C#-HDL-Simulation noch ein Synthesenachweis.
