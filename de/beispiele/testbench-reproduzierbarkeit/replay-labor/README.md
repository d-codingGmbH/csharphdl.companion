# EX-059 · Portabler FIFO-Versuch

Dieser Versuch prüft einen in C# HDL beschriebenen Acht-Bit-FIFO mit zwei Plätzen. Ein Python-Scoreboard berechnet die erwarteten Portwerte aus einer Warteschlange. Die native Simulation und die in Icarus und GHDL ausgeführten HDL-Exporte erhalten dieselben Eingaben.

## Start

Das .NET SDK 10.0.403 des Companions, Python 3.8 oder neuer, Icarus Verilog mit `iverilog` und `vvp` sowie GHDL mit VHDL-2008-Unterstützung werden benötigt. Die ausführbaren Programme müssen im Suchpfad liegen oder über `--dotnet`, `--iverilog`, `--vvp` und `--ghdl` angegeben werden. Der [NuGet-Restore](../../../README.md) lädt die C#-HDL-Pakete für den [Companion-Runner](../../praxis-listings/Runner/Runner.csproj). Alle drei Simulatoren sind für den vollständigen Versuch erforderlich.

Aus diesem Verzeichnis starten. Der Lauf baut den Companion-Runner selbst.

```sh
python3 run.py --output lauf
python3 run.py --replay lauf/clean-full/stimulus.json
```

Der erste Aufruf erzeugt das neue Verzeichnis `lauf`. Der zweite liest die gespeicherten Eingaben direkt ein. Ohne `--output` entfernt das Skript seine temporären Versuchsdaten nach dem Lauf. Für einen weiteren aufbewahrten Lauf einen neuen Verzeichnisnamen wählen.

## Was wird verglichen?

[Fifo.cs](Fifo.cs) beschreibt die Schaltung. [scenario.py](scenario.py) erzeugt acht Angebote mit Seed 8705 und modelliert die Transfers als Entnahmen und Einfügungen in einer Warteschlange. Der Sender hält ein blockiertes Angebot. Das Scoreboard vergleicht Bereitschaft und Gültigkeit sowie das Datenwort bei gültigem Ausgang vor und nach jeder steigenden Flanke. [benches.py](benches.py) bindet die Ports über die Exportmetadaten und erzeugt die zwei externen Testbenches. Die Sollwerte stammen auf allen drei Wegen aus dem Scoreboard.

[run.py](run.py) führt fünf Fälle aus. `clean-full` und `clean-reduced` müssen bestehen. Für die drei Fehlerfälle invertiert der Treiber Bit 0 des Ausgangsdatenbusses im Quelltext im Speicher und exportiert das geänderte Modell erneut. `fault-full` liefert die erste Abweichung. `fault-prefix` behält nur die beiden Flanken bis zu dieser Meldung. `fault-reduced` setzt zusätzlich das unbeachtete Byte der Resetflanke auf null. Alle drei müssen denselben ersten Fehler ergeben.

| Beobachtung | Erwartetes Ergebnis für die Fehlerfälle |
| --- | --- |
| Logische Beobachtung | Flanke 1 bei 30 fs, Settled |
| Signal | OutData bei gültigem Ausgang |
| Soll / Ist | 0x2E / 0x2F |
| Abtastzeit in Icarus und GHDL | 31 fs |

Jeder gespeicherte Fall enthält die konkrete Eingabedatei, den nativen Auftrag, Verilog, VHDL, Exportmetadaten und beide HDL-Abtastprotokolle. Die 1 fs Abstand zwischen Taktflanke und HDL-Beobachtung ordnen die Ereignisse dieses RTL-Versuchs. Die Modellrechnung verwendet keine physische Gatterlaufzeit. Der kurze Fall isoliert die erste Datenabweichung. Den Austausch eines Wortes bei vollem Puffer und das anschließende Leeren erreicht die achtflankige Folge.
