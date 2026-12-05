# EX-018: Setup und Hold an einem vereinfachten Pfad

Dieses didaktische Beispiel rechnet frei erfundene Zahlen für einen einzelnen Register-zu-Register-Pfad nach. `faelle.json` enthält Eingaben, `rechnung.pseudo` zeigt die Rechenregeln und `pruefung.py` führt die Arithmetik als separaten Hostcheck aus. Es wurde kein STA-Werkzeug ausgeführt; die Werte sind weder ein Zielprofil noch ein tatsächlicher Timingbericht oder Hardwaremessungen.

## Bezug und Annahmen

Alle Zeiten sind in Nanosekunden. Eine aktive Launch-Flanke trifft zum Bezugspunkt `t=0` am sendenden Register ein. Das empfangende Register erhält die dazugehörige aktive Capture-Flanke bei `t=+0,20 ns`; entsprechend ist `skew = capture arrival - launch arrival = +0,20 ns`. Beide Register verwenden hier denselben idealen 10-ns-Takt, ohne Phasenverschiebung oder Mehrzyklusannahme. Für Setup gilt die nächste Capture-Flanke, für Hold diejenige zur betrachteten Launch-Flanke. Setup- und Hold-Uncertainty sind bewusst getrennte, vorgegebene Margen. Das Modell fasst kombinatorische Daten- und Leitungsverzögerung in je einem Maximal- und Minimalwert zusammen.

| Gemeinsame Eingabe | Wert |
| --- | ---: |
| Taktperiode | 10,00 ns |
| Capture-minus-Launch-Skew | +0,20 ns |
| Setup-Uncertainty / Hold-Uncertainty | 0,10 / 0,05 ns |
| Clock-to-Q max / min | 1,00 / 0,30 ns |
| Setupzeit / Holdzeit des Empfängers | 0,30 / 0,20 ns |

Die Ankunftszeit ist jeweils relativ zur Launch-Flanke angegeben. Eine positive Setup-Uncertainty zieht verfügbare Zeit ab; eine positive Hold-Uncertainty erhöht die Mindestanforderung. Mit `Dmax` und `Dmin` für die Datenpfadverzögerungen lauten die Regeln dieses Beispiels:

```text
setup arrival  = tCQmax + Dmax
setup required = period + skew - setup uncertainty - setup time
setup slack    = setup required - setup arrival

hold arrival   = tCQmin + Dmin
hold required  = skew + hold uncertainty + hold time
hold slack     = hold arrival - hold required
```

Die Setup-Anforderung beträgt `10,00 + 0,20 - 0,10 - 0,30 = 9,80 ns`; die Hold-Anforderung `0,20 + 0,05 + 0,20 = 0,45 ns`. Ein negativer Slack bezeichnet eine Verletzung der jeweiligen hier angenommenen Bedingung; ein nicht negativer Slack erfüllt sie für diesen einzelnen betrachteten Fall.

## Zwei fiktive Pfadvarianten

| Variante | Dmax / Dmin | Setup-Ankunft / Anforderung / Slack | Hold-Ankunft / Anforderung / Slack |
| --- | --- | --- | --- |
| A | 9,00 / 0,50 ns | 10,00 / 9,80 / **−0,20 ns** | 0,80 / 0,45 / **+0,35 ns** |
| B | 7,80 / 0,35 ns | 8,80 / 9,80 / **+1,00 ns** | 0,65 / 0,45 / **+0,20 ns** |

Variante A verfehlt hier Setup, erfüllt aber Hold. Die angenommene Datenpfadvariante B verkürzt den Maximalpfad und erfüllt Setup in diesem Modell. Zugleich ist auch ihr Minimalpfad kürzer: Hold bleibt bei den vorgegebenen Zahlen positiv, der Abstand sinkt jedoch von 0,35 auf 0,20 ns. Eine Setup-Verbesserung beweist deshalb nicht die Einhaltung von Hold. Die Zahlen beschreiben eine hypothetische Änderung, keine zugesicherte Optimierung eines realen Entwurfs.

## Hostprüfung und Grenzen

Voraussetzung ist Python 3.9 oder neuer. Vom Buchprojekt aus:

```sh
python3 beispiele/timing/pruefung.py
python3 beispiele/timing/pruefung.py --inject-fault
```

Der erste Lauf berechnet Setup und Hold mit Dezimalarithmetik und vergleicht Ankunft, Anforderung und Slack mit den obigen unabhängig festgelegten Sollwerten. Er meldet für A `setup slack -0.20 ns; hold slack +0.35 ns`, für B `setup slack +1.00 ns; hold slack +0.20 ns` und endet nach `PASS: EX-018 matches independent expected values; host calculation only` mit Status 0.

Der Fehlerfall verändert nur im Arbeitsspeicher den Minimalpfad von B auf `0,05 ns`: Die Hold-Ankunft wäre `0,30 + 0,05 = 0,35 ns`, der Hold-Slack `0,35 - 0,45 = -0,10 ns`. Der Check erkennt abweichende Eingabe und Ergebnisse und endet mit Status 1. Er verändert keine Quelldatei; er prüft nicht alle möglichen Fehlerfälle.

Dieser Ablauf betrachtet nur eine idealisierte Flankenbeziehung und einen Pfad. Ein realer Nachweis muss unter anderem die gültigen Takt- und I/O-Constraints, Pfadabdeckung, mögliche Ausnahmen, Zelltiming, Verdrahtung, Prozess-, Spannungs- und Temperaturecken sowie relevante Unsicherheiten und Korrelationen berücksichtigen. Konkrete Werkzeuge können Bezugssysteme, Unsicherheiten und Berichtsgrößen anders darstellen; Doppeleinrechnung muss vermieden werden. Ein positiver Wert hier belegt deshalb weder Timingabschluss noch das Verhalten eines implementierten Geräts.
