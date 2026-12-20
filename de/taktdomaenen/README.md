# Zwei Takte, ein Auftrag

Diese Versuche gehören zu den Kapiteln 3.9, 3.15 und 3.42. Notieren Sie zuerst, welche CPU-Phase Sie bei einer Anforderung um 105 550 ns für die ungünstigste halten. Begründen Sie die Entscheidung mit der ersten Flanke, die einen neuen Wert sehen kann.

## Mit Papier und Python

Starten Sie hier `python3 phases.py` mit Python ab 3.10. Die unabhängige Rechnung sucht die jeweils nächste zulässige Flanke in Schritten von 1 ns. Sie braucht keine SDK-Installation. Die drei Tabellen enthalten die gespeicherten Ergebnisse. Sie lassen sich auch mit einer Tabellenkalkulation öffnen.

| Datei | Inhalt |
| --- | --- |
| [prediction.csv](prediction.csv) | Prognose aus der Professional-Analyse mit je einer Zeile pro Block |
| [rtl.csv](rtl.csv) | Aus der gemeinsamen RTL-Simulation stammende Zeitpunkte von Statistik, Anforderung, CPU-Start, Meldung und Freigabe |
| [faults.csv](faults.csv) | RTL-Fehlerfälle. 1 erzwingt einen Schreibfehler der DMA bei Wort 71, 2 einen Fehler beim Melden. |

Verbinden Sie die ersten beiden Tabellen über `mode`, `phase_ns` und `block`. `cpu` kopiert per Software, `dma` nutzt eine Quelle und `ping` wechselt zwischen zwei Quellbanken. In jeder Variante ist nur eine Übergabe offen. Die Dauer beginnt bei `ready_ns` und endet bei `notice_ns`. Eine 1 in `deadline_met` bedeutet höchstens 15 000 ns. Bei 30 und 31 ns Phase muss die erste DMA-Meldung um 111 790 bzw. 111 751 ns eintreffen. Die Gesamtzahl der eingehaltenen Fristen beträgt 0, 120 und 120.

Versuchen Sie als Gegenprobe, in einer Kopie die Zeile für den zweiten Block zu verdoppeln oder eine Zeit um 40 ns zu ändern. Der Prüfer muss den Fehler erkennen. Er erzeugt keine neue RTL-Simulation. Die Werte im CSV sind digitale Simulationszeiten, keine Messungen an einer Platine.

## Mit C# HDL

Die beiden eigenen Projekte verwenden .NET 10 und die Community-Pakete 1.2.0. Führen Sie die folgenden Befehle in diesem Ordner aus. Wählen Sie für jeden Start des zweiten Projekts ein neues Ausgabeverzeichnis.

```sh
dotnet run --project Operands
dotnet run --project Transfer -- archives
python3 phases.py --archives archives
```

[Operands](Operands/Hardware.cs) prüft 14 Beobachtungen. Die Schritte 5, 7 und 9 liefern die Paare (3, 3), (5, 3) und (5, 5). Schritt 13 liest zwei verschiedene Adressen und liefert (5, 9). Register null und Weiterleitung liegen außerhalb des Speicherbausteins.

[Transfer](Transfer/Hardware.cs) übergibt eine vier Bit breite Blockkennung. Die native Simulation lässt bei 160 ns einen Auftrag mit sofort bereitem Empfänger starten. Bei Phase 0 erscheint er bei 280 ns, bei Phase 5 schon bei 245 ns. Der logische Nullpunkt folgt in diesem kurzen Test 1 ns nach der Initialisierung. Im separaten [Arbeitsprogramm](Transfer/Program.cs) für die Station kommen die lokalen Bearbeitungszeiten hinzu. Das Programm bindet 120 Austauschdateien und liest sie erneut ein. Die gespeicherten Prüfsummen beziehen sich auf die unveränderten Quellen einschließlich Zeilenenden.

Die Abläufe der Professional Edition liegen als Prognosetabelle bei. Die Rechnung mit Python kann man unabhängig nachvollziehen. Das Modell beschreibt den Übergabepfad und die angenommenen Bearbeitungszeiten. Die zugehörigen RTL-Daten stammen von der vollständigen Schaltung mit Speicher und Prozessor.
