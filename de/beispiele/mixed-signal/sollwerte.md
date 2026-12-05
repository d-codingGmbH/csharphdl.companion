# EX-030: Ideale Abtastung und Quantisierung

Dieses Beispiel definiert einen **didaktischen idealen** unipolaren 3-Bit-Wandler. `adc.pseudo` ist nicht ausführbarer Pseudocode, `pruefe.py` ein davon getrenntes Python-Hostmodell mit exakten rationalen Zahlen. Es wird kein analoges Gleichungssystem gelöst, keine HDL-Simulation durchgeführt und kein realer Wandler geprüft.

## Skala, Zeit und Regeln

Die nominelle Referenzspanne beträgt 0 bis 1 V; eine Schrittweite ist Δ = 1/8 V. Die Ausgabecodes sind die ganzen Zahlen `0..7`. Code `c` entspricht bei idealer Rekonstruktion `c·Δ`; der größte rekonstruierte Wert ist somit 7/8 V, obwohl der nominelle obere Referenzwert 1 V beträgt. Diese konkrete Skalenkonvention ist Teil des Beispiels und keine universelle ADC-Konvention.

Das ideale Modell tastet bei `t = 0, 1, ..., 9 ns` momentan ab. Für jedes ganzzahlige `k = 0..8` gilt der Tabellenwert in `[k, k+1) ns`; ab `9 ns` gilt bis auf Weiteres der letzte Wert. Die Umschaltung am ganzzahligen Zeitpunkt gehört also zum neuen Intervall. Für negative Zeitpunkte ist diese Testwellenform nicht definiert.

Zunächst wird die Spannung durch Δ geteilt und auf den nächsten ganzzahligen Code gerundet. Bei exakt halbem Abstand entscheidet die größere ganze Zahl: `r = floor(V/Δ + 1/2)`. Das gilt auch für negative Eingänge; es ist keine allgemeine Aussage über die Rundung eines realen Wandlers. Anschließend wird `r` auf `0..7` begrenzt. Das Begrenzungsflag ist genau dann gesetzt, wenn sich der gerundete Wert durch diese Begrenzung ändert. So liegt bei `15/16 V` ein Gleichstand zwischen den hypothetischen Stufen 7 und 8 vor: Die Rundung wählt 8 und die Begrenzung liefert 7. Auch ein Wert innerhalb der nominellen Referenzspanne kann somit nach dieser Definition begrenzt werden.

Wir definieren alle Fehler als rekonstruierte Spannung minus Eingangsspannung:

- Quantisierungsanteil `e_q = r·Δ − V` vor Begrenzung.
- Begrenzungsanteil `e_s = (c − r)·Δ`.
- Gesamtabweichung `e = e_q + e_s = c·Δ − V`.

Für diesen Rundungsvertrag gilt `|e_q| ≤ Δ/2 = 1/16 V`. Ohne Begrenzung ist der Gesamtfehler gleich dem Quantisierungsanteil und damit ebenfalls so beschränkt. Bei Begrenzung kann der Gesamtfehler größer sein: Bei 1 V ist `e_q=0`, `e_s=−1/8 V` und damit `e=−1/8 V`. Eine solche Aussteuerungsüberschreitung darf nicht mit dem halben-LSB-Quantisierungsfehler verwechselt werden.

## Unabhängig vorgegebene Sollwerte

Spannungen und Fehler sind in Volt, Zeitpunkte in Nanosekunden; alle Werte sind exakt. `S` kennzeichnet aktive Begrenzung.

| t | Eingang | code | S | e_q | e_s | e |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | −1/8 | 0 | 1 | 0 | +1/8 | +1/8 |
| 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 1/16 | 1 | 0 | +1/16 | 0 | +1/16 |
| 3 | 3/16 | 2 | 0 | +1/16 | 0 | +1/16 |
| 4 | 7/16 | 4 | 0 | +1/16 | 0 | +1/16 |
| 5 | 7/8 | 7 | 0 | 0 | 0 | 0 |
| 6 | 15/16 | 7 | 1 | +1/16 | −1/8 | −1/16 |
| 7 | 1 | 7 | 1 | 0 | −1/8 | −1/8 |
| 8 | 9/8 | 7 | 1 | 0 | −1/4 | −1/4 |
| 9 | 1/32 | 0 | 0 | −1/32 | 0 | −1/32 |

Die Hostprüfung vergleicht zusätzlich je drei Werte knapp unter, genau auf und knapp über den Grenzen `−1/16`, `1/16` und `15/16 V`, jeweils im Abstand `1/1024 V`. Insbesondere ist bei `−1/16 V` die Begrenzung in diesem Modell noch nicht aktiv, bei `15/16 V` hingegen schon.

## Aufrufe und Grenzen

Benötigt wird Python 3 mit Standardbibliothek. Im Buchverzeichnis:

```sh
python3 beispiele/mixed-signal/pruefe.py
python3 beispiele/mixed-signal/pruefe.py --defekt rounding
python3 beispiele/mixed-signal/pruefe.py --defekt saturation
python3 beispiele/mixed-signal/pruefe.py --defekt zeitpunkt
```

Der Normallauf endet mit `PASS: EX-030 exact sample and quantization fixtures; host model only` und Exitcode 0. `rounding` ersetzt die definierte Rundung durch Abrunden und wird am Gleichstand bei `t=2 ns` entdeckt. `saturation` lässt die Codebegrenzung weg und wird bei `t=0 ns` entdeckt. `zeitpunkt` verschiebt jede Abtastung um genau 1 ns und weicht bereits bei `t=0 ns` vom erwarteten Eingang und Begrenzungsflag ab. Alle drei Fehlerläufe enden mit Exitcode 1; unbekannte Optionen führen zu Exitcode 2.

Die Wellenform ist eine vordefinierte Funktion, keine gelöste analoge Schaltung. Das Modell beinhaltet weder Abtastapertur, Jitter, Rauschen, Nichtlinearität, Referenzfehler, Wandlungslatenz noch elektrische Ein- und Ausgangseigenschaften. Die Skalen- und Fehlerschranken gelten nur für den hier angegebenen idealen Vertrag. Tatsächliches Mixed-Signal-Verhalten benötigt konkrete Bausteindaten, Analogmodelle, geeignete Werkzeuge und eigene Nachweise.
