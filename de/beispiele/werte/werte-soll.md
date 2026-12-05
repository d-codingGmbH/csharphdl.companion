# EX-004: unabhängig hergeleitete Sollwerte

Diese Sollwerte folgen aus den im Buch festgelegten mathematischen Annahmen; sie sind kein Ergebnis einer Ausführung oder eines C#-HDL-Werkzeugs. `werte.pseudo` ist nicht ausführbar und keine C#-HDL-Syntax. Konkrete Typen, Operatoren und Konversionen des Produkts sind erst nach Klärung von O01/O02 verbindlich; die Beispiele gelten ausschließlich für binäre Muster und die ausdrücklich genannten Interpretationen.

- `1101` unsigned ist 13; Nullen links ergänzen ergibt `00001101`, weiterhin 13.
- `1101` als Vier-Bit-Zweierkomplement ist −3; Erweiterung des Vorzeichenbits ergibt `11111101`, weiterhin −3.
- Vier-Bit-Zweierkomplement `0111` ist 7 und `0011` ist 3; die mathematische Summe 10 liegt außerhalb des Bereichs −8 bis 7. Ihre untersten vier Bits sind `1010`, als Vier-Bit-Zweierkomplement −6; das ist ein vorzeichenbehafteter Überlauf.
- Die untersten vier Bits von `00011101` sind `1101`: unsigned 13, als Zweierkomplement −3. Die Ausgangsinterpretation ändert das abgeschnittene Bitmuster nicht, die Ergebnisinterpretation ändert jedoch dessen Zahlenwert.
- Vier Bit `1111` und `0001` sind unsigned 15 und 1, also ist das erste größer. Im Zweierkomplement sind es −1 und 1, also ist das erste kleiner.

Für die spätere Umsetzung sind API-/Wertvertrag, Quellenstand, ausgeführte Fälle und Fehlerfall zu dokumentieren. Prüfungen auf C#-HDL-Ausführung, Simulation, Synthese und Timing sind nicht durchgeführt.
