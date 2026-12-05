# ADC-Labor: Vom belasteten Eingang zum Schaltentscheid

Warum ergeben zwei verschiedene Spannungen dieselbe Regelentscheidung? In diesem Versuch vergleichen Sie die geschlossene Sprungantwort eines RC-Eingangs mit zwei ngspice-Läufen. Icarus Verilog simuliert für jede der drei Eingangsfolgen denselben getakteten Schmitt-Regler. Ein zweiter Versuch verschiebt eine einzelne Flanke um eine Femtosekunde.

## Start

Sie benötigen Python 3.8 oder neuer, ngspice und Icarus Verilog mit den Programmen `iverilog` und `vvp` im Suchpfad. Getestet mit ngspice 47 und Icarus Verilog 13.0. Öffnen Sie in diesem Ordner ein Terminal.

```sh
python3 run.py --output lauf
python3 run.py --output fruehe-flanke --shift-first
```

Der erste Aufruf muss erfolgreich sein. Der zweite muss mit Status 1 enden und für die erste Flanke im groben Lauf eine Abweichung von −1 fs bei gleichem Bit 0 melden. Die Ausgabeordner müssen neu sein. Ohne `--output` werden die Arbeitsdaten nach dem Lauf entfernt. Mit `--ngspice`, `--iverilog` und `--vvp` können Sie die Programme auch über absolute Pfade angeben. Für eine verschobene Icarus-Installation benennt `--ivl-dir` den Ordner mit den Compilerkomponenten.

## Schaltung und unabhängige Referenz

Die Quelle in `loaded-rc.cir` steigt bei 12 und 50 ns von −0,2 auf 1,0 V und fällt bei 34 und 63 ns auf −0,2 V zurück. Ein Serienwiderstand von 50 Ω speist den ADC-Knoten, an dem 950 Ω und 200 pF parallel gegen Masse liegen. Bei der anfänglichen Gleichspannung stellt sich −190 mV ein, bei dauerhaft hohem Pegel 950 mV. Die Zeitkonstante beträgt 9,5 ns. Die Abtastzeitpunkte liegen von 10 bis 70 ns in Abständen von 10 ns.

`reference.csv` enthält vorgegebene, unabhängig von den Simulatorläufen berechnete Sollwerte. `step_uv` verwendet ideale Quellensprünge. Für das Zeitintervall Δt mit festem belastetem Zielwert b und Anfangsspannung v₀ gilt v = b + (v₀ − b) exp(−Δt/τ). `ramp_uv` enthält die geschlossene Lösung mit linearer Anstiegszeit von 0,1 ns und Abfallzeit von 0,2 ns. Für ein linear wanderndes belastetes Ziel b(t) = b₀ + m t gilt innerhalb eines Abschnitts v(t) = b₀ + m(t − τ) + (v₀ − b₀ + mτ) exp(−t/τ). Dabei beginnt t für jeden Abschnitt wieder bei null, und die Endspannung geht als Anfangsspannung in den nächsten Abschnitt ein. Die beiden Spalten stehen in Mikrovolt. `adc8` quantisiert die ganzzahligen Mikrovolt der Sprungantwort mit einer Schrittweite von 4096 µV und sättigt auf 0 bis 255. `sense` gibt die Entscheidung des Schmitt-Reglers an. Der vorherige Zustand entscheidet zwischen 400 und 500 mV. An der unteren Schwelle wird gelöscht, an der oberen gesetzt.

## Auswerten

| Einstellung | Maximalschritt | reltol | abstol | vntol | Zulässiger Fehler zur Rampenreferenz bei der Abtastung |
| --- | ---: | ---: | ---: | ---: | ---: |
| coarse | 0,1 ns | 1e-8 | 1e-12 A | 1e-9 V | 40 µV |
| fine | 0,05 ns | 1e-10 | 1e-14 A | 1e-11 V | 15 µV |

1. `run.py` berechnet die ideale Sprungantwort und den Acht-Bit-Code. Es prüft beide gegen die Tabelle, erstellt die beiden Netzlisten und ruft ngspice auf. Öffnen Sie `lauf/fine/voltage.dat`. Die beiden Spalten sind Solverzeit in Sekunden und Knotenspannung in Volt.
2. In `lauf/fine/acquisitions.csv` sehen Sie für jede Abtastung beide benachbarten Originalwerte, die interpolierte Spannung und zwei absolute Differenzen. Bei 40 ns beträgt der Abstand zum Sprungmodell rund 6,11 mV. Für jede Probe sind bis zu 7 mV erlaubt. Der Abstand zur **Rampenreferenz** liegt in einem anderen Größenbereich. Im feinen Beispiellauf betrug sein Maximum rund 0,63 µV. Unterschiedliche interne Schrittfolgen können die letzten Stellen ändern.
3. `controller.sv` begrenzt die gerundeten Mikrovoltwerte auf 0 bis 750000. Sein Schmitt-Register liefert die sieben Abtastentscheidungen; das Ausgangsregister übernimmt jeweils die vorige. Prüfen Sie in `lauf/sampled/edges.log`, `lauf/coarse/edges.log` und `lauf/fine/edges.log` die Zeilen mit `EDGE`. Die Spalten sind Flankennummer, relative Zeit in ganzen Femtosekunden, SENSE und CONTROL nach Registerübernahme. Lesen Sie SENSE an den Flanken 1 bis 7, CONTROL an den Flanken 2 bis 8. Beide ergeben `0010010`. Die achte Flanke macht das letzte Ergebnis sichtbar.
4. Zum Vergleich mit absoluten Zeiten addiert das Programm den Ursprung 9007199247240999 fs als ganze Zahl. Bei der ersten Abtastung erwartet es 9007199257240999 fs. In `fruehe-flanke/coarse/edges.log` liegt die erste Flanke im Simulator tatsächlich bei 9999999 statt 10000000 relativen Femtosekunden. Die nächste Flanke liegt wieder auf dem Sollraster. Gleiche Bitfolgen allein würden den Fehler übersehen.

Der Versuch führt Netzliste und Regler eigenständig aus. Die Sprungantwort wird mit Python berechnet. Der im Kapitel besprochene C#-HDL-Vergleich verwendet zusätzlich den nativen abgetasteten ADC mit registriertem Acht-Bit-Ausgang.
