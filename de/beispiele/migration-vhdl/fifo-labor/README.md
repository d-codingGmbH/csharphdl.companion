# EX-023 · Einen FIFO migrieren und eine VHDL-IP binden

Zwei Versuche beantworten unterschiedliche Fragen. Der Ringpuffer vergleicht eine VHDL-2008-Referenz mit einer editierbaren C#-HDL-Beschreibung. Das zweite Experiment belässt das Register in seiner VHDL-Bibliothek und prüft die Anbindung zwischen einem nativen Treiber und einem nativen Beobachter.

## Ausführen

Stellen Sie die Community-Pakete mit NuGet wieder her, wie im [Einstieg der deutschen Ausgabe](../../../README.md) beschrieben. Benötigt werden Python ab 3.10, .NET SDK 10 und GHDL mit VHDL-2008-Unterstützung. Starten Sie die Befehle in diesem Verzeichnis. Bei Bedarf bezeichnen die Umgebungsvariablen `DOTNET` und `GHDL` die jeweiligen Programme. Die Prüfungen bauen und simulieren in temporären Verzeichnissen.

```sh
python3 check.py
python3 ip.py
```

Alle vier Geometrien und beide Bindungsfälle müssen bestehen. Für die VHDL-Referenz allein genügt `python3 check.py --ghdl-only`. Die Gegenproben sollen jeweils mit einem von null verschiedenen Status enden.

```sh
python3 check.py --negative
python3 ip.py --wrong-architecture
```

## Ein FIFO, vier Bindungen

[fifo.vhd](fifo.vhd) ist ein parametrisierter Ringpuffer. Eine Generate-Schleife erzeugt genau einen getakteten Schreibprozess pro Speicherplatz. Die dazu verfasste [C#-HDL-Definition](Fifo.cs) benutzt ein RAM mit einem registrierten Leseausgang. Das Labor beginnt mit diesen zwei Beschreibungen. [check.py](check.py) erzeugt aus W=5 oder 8 und D=2 oder 4 jeweils eine geschlossene C#-Wurzel. [Host.cs](Host.cs) kompiliert sie mit dem gemeinsamen Buchtreiber, führt sie nativ aus und exportiert das Modell neu. GHDL simuliert die Referenz und jeden VHDL-Export. Die Arbeitskopie für den zweiten Durchgang invertiert Bit 0 jedes eingetragenen Wortes mittels `Hw.Read(Data) ^ Hw.U<W>(1)`.

* Die steigende Flanke übernimmt Aufträge. Reset hat Vorrang und leert den FIFO. Eine Entnahme im leeren Zustand und ein Einfügen im vollen Zustand ohne gleichzeitige Entnahme werden ignoriert. Für den Ausgang wird auf jeder erfolgreichen Entnahme der gelesene Wert geprüft.
* Im vollen Ring dürfen Einfügen und Entnehmen an derselben Flanke stattfinden. Die Adressen fallen zusammen, das alte Wort muss erscheinen. Der Füllstand bleibt D. Bei leerem Ring und gleichzeitigem Einfügen und Entnehmen wird nur das Einfügen angenommen.
* Das Sollmodell verwendet eine Warteschlange ohne RAM, Ringzeiger oder Kollisionsmodus. Für W=5, D=2 und die Einträge 16, 17 bringt der weitere Einfügeversuch mit 7 bei vollem Puffer keine Änderung. Gleichzeitiges Entnehmen und Einfügen von 5 sowie zwei anschließende Entnahmen ergeben 16, 17, 5. Nach der Schreibpfadänderung lauten die Ergebnisse 17, 16, 4. Die erste Gegenprobe behält die alten Sollwerte bei und meldet beim ersten gelesenen Wort 16 erwartet, 17 beobachtet.

## Eine VHDL-Architektur unverändert verwenden

[mask_pkg.vhd](mask_pkg.vhd) definiert die XOR-Funktion in der Bibliothek `legacy`. [masked_reg.vhd](masked_reg.vhd) definiert die Entity und zwei Architekturen in `model_lib`. [ip.py](ip.py) schließt Breite und Maske, bindet `model_lib.masked_reg(rtl)` und führt den folgenden gerichteten Versuch aus. Ein natives C#-HDL-Modul liefert die Eingangswörter. GHDL taktet die IP und schreibt das unveränderte neunwertige Ausgangswort vor der ersten Flanke sowie nach jeder Datenübernahme. Ein frischer nativer Beobachter verarbeitet die auf vierwertige Wörter projizierte Folge. [Boundary.cs](Boundary.cs) steuert die nativen Instanzen.

| W, BIAS | Eingangswörter (dezimal) | Ausgangswörter (dezimal) | Start in VHDL / nativ |
| --- | --- | --- | --- |
| 5, 5 | 0, 16, 31 | 5, 21, 26 | `UUUUU` / `XXXXX` |
| 8, 3 | 0, 128, 255 | 3, 131, 252 | `UUUUUUUU` / `XXXXXXXX` |

Die Werte folgen aus bitweisem XOR mit der gebundenen Maske. Der Versuch akzeptiert im Rohprotokoll ausschließlich die hier erwarteten Symbole `U`, `0` und `1`. Das Rohwort und seine Projektion werden getrennt verglichen. Die Architektur `bypass` hat dieselben Typen und reicht die Daten durch. Die zweite Gegenprobe bindet sie erfolgreich und findet bei fünf Datenbits schon für das erste Wort 0 anstelle von 5.
