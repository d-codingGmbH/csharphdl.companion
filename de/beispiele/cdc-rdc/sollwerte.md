# EX-027: Pegelabtastung und verlorener Kurzpuls

Dieses didaktische Hostmodell zeigt eine ideale digitale Abtastung eines einzelnen Pegels durch zwei Stufen im Zieltakt. `synchronisator.pseudo` ist eine nicht ausführbare Skizze, kein C#-HDL-Listing. Der Python-Lauf prüft ausschließlich das hier formulierte Modell und seine von Hand festgelegte Sollspur. Es werden weder HDL übersetzt noch reale Schaltungen, Taktübergänge oder Resetfreigaben geprüft.

## Annahmen und Sollwerte

Die Zahlen sind beliebige Zeiteinheiten. Die Zielabtastung erfolgt bei t = 2, 6, 10, 14, 18, 22 und 26 sowie 30; ein gleichmäßiger Abstand von 4 wird vorausgesetzt. Vor der ersten Abtastung stehen beide Stufen auf 0. Ein zur Laufzeit betätigter Reset und seine Freigabe sind nicht modelliert. Die Quellenwechsel fallen absichtlich nicht auf Abtastzeitpunkte. Bei jeder Abtastung übernimmt Stufe 1 den aktuellen Quellenpegel und Stufe 2 den **alten** Wert von Stufe 1. Die beiden Zustandsänderungen werden als gleichzeitig behandelt; eine nachgeschaltete synchrone Logik kann im selben Takt ihrerseits noch den alten Wert von Stufe 2 sehen.

Für den Pegelfall ist der Eingang ab t = 3 bis unmittelbar vor t = 19 gleich 1 und sonst 0. Die unabhängig aufgestellte Sollspur lautet:

| t | Eingang | Stufe 1 nach Flanke | Stufe 2 nach Flanke |
|---:|---:|---:|---:|
| 2 | 0 | 0 | 0 |
| 6 | 1 | 1 | 0 |
| 10 | 1 | 1 | 1 |
| 14 | 1 | 1 | 1 |
| 18 | 1 | 1 | 1 |
| 22 | 0 | 0 | 1 |
| 26 | 0 | 0 | 0 |
| 30 | 0 | 0 | 0 |

Im zweiten Lauf ist der Eingang nur im Intervall 7 ≤ t < 9 gleich 1. Dieser Puls liegt vollständig zwischen den Abtastungen bei t = 6 und t = 10. Beide Stufen bleiben bei jeder der acht Abtastungen 0. Der Puls ist tatsächlich vorhanden, wird hier aber nicht beobachtet: Ein Pegelsynchronisator ist ohne zusätzliche Anforderungen kein zuverlässiger Ereignistransport. Für Ereignisse kommen je nach Vertrag etwa Quittierung oder andere geeignete Übergabeverfahren in Frage.

## Aufrufe

Mit Python 3 aus dem Buchverzeichnis:

```sh
python3 beispiele/cdc-rdc/pruefe.py
python3 beispiele/cdc-rdc/pruefe.py --defekt kaskade
```

Der Normallauf zeigt beide Spuren, endet mit `PASS: EX-027 level trace matches and short pulse is missed; host model only` und Rückgabecode 0. Die Option `--defekt kaskade` ersetzt im Modell den alten Wert von Stufe 1 durch deren gerade neu abgetasteten Wert. Die Stufe 2 wechselt dadurch beim Pegelfall fälschlich schon bei t = 6 und t = 22; die Sollwerte melden beide Abweichungen und der Prozess liefert 1. Der Kurzpuls allein erkennt diese Mutation nicht, da er an keiner Zielkante anliegt. Eine unbekannte Option wird von der Argumentprüfung mit Exitcode 2 zurückgewiesen.

Das Modell behandelt Pegel als ideale Nullen und Einsen; es kennt keine metastabilen Zustände, Auflösezeiten, Analogeffekte, Setup-/Hold-Verletzungen, Platzierung oder Taktunsicherheit. Es berechnet keine Ausfallwahrscheinlichkeit oder MTBF und belegt weder eine CDC- noch eine RDC-Freigabe. Der Nachweis realer Zuverlässigkeit und korrekter Resetbehandlung erfordert ein konkret spezifiziertes Design, passende Werkzeuge, Technologieannahmen und dokumentierte Prüfungen.
