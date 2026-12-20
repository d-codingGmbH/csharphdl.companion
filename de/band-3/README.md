# Band 3 · Vom Entwurf zum Vergleich

Welche Änderung beschleunigt den Vierkanalfilter LP-03, ohne eine Probe zu verlieren? Beginnen Sie mit dem Taktplan. Vergleichen Sie dann das Verhalten der Schaltungen und erst danach den Aufwand für die Implementierung.

Kopieren Sie den ganzen Ordner `de/`. Darin liegen auch die [Quellen des RV32I-Kerns LP-02](../beispiele/rv32i-kern/README.md) und die [Versuche mit zwei Takten](../taktdomaenen/README.md). Die Befehle auf dieser Seite starten in `de/band-3/`. Unter Windows können Sie `python3` durch `py -3` ersetzen.

## Ein Versuch in fünf Minuten

Python ab 3.10 genügt. Die Skripte kommen mit der Standardbibliothek aus. Sagen Sie zuerst voraus, wann der erste Wert bei einem transparenten Puffer und bei einem Register ankommt.

```sh
python3 check.py EX-157
python3 check.py LP-03
python3 check.py --verify
```

Ohne Stau liefert der transparente Puffer den ersten Wert an Flanke 0, das Register an Flanke 1. Bei LP-03 wechseln sich vier Kanäle ab. Verfolgen Sie in [fir_burst.py](optimierung/fir_burst.py), wie lange die vier Ergebnisse bei einem Schub warten. Bei einer einzelnen Kennung sehen Sie auch die Ausgaben der zugehörigen Programme. Ohne Kennung startet der Prüfer jedes Python-Programm einmal. Mit `--verify` kontrolliert er vorher die Originaldateien anhand von [SHA256SUMS](SHA256SUMS). Nach eigenen Änderungen lassen Sie die Option weg.

## Die Hardware ausführen

Öffnen Sie [Band-3.slnx](../Band-3.slnx) oder verwenden Sie die Kommandozeile. Die Projektmappe verwendet das .NET SDK 10.0.403 und bezieht die Community-Pakete 1.2.0 von NuGet. Die [beiden Stereo-Projekte](stereo/README.md) besitzen eine eigene Paketquelle für das mitgelieferte Quellpaket und eigene Sperrdateien. Führen Sie die dort genannten vier Befehle in jedem Projekt getrennt aus.

```sh
dotnet restore ../Band-3.slnx
dotnet build ../Band-3.slnx --no-restore
dotnet run --no-build --project schaltungen/FirF
dotnet run --no-build --project schaltungen/FirSplit -- --export .work/split
python3 kern/core.py --exchange .work/kernel
```

FirF meldet 226 geprüfte Zustände, FirSplit 272. Der [gemeinsame Prüfstand](schaltungen/Program.cs) legt die Eingangsbits aus `cases.json.gz` an und vergleicht jeden Ausgang. Eine Zeile beschreibt einen Beobachtungszeitpunkt. Für eine Gegenprobe entpacken Sie die Vektoren in eine Kopie, ändern dort ein Ausgangsbit und übergeben die JSON-Datei nach `--` als einziges Argument. Der Prüfstand muss die abweichende Zeile melden.

Wählen Sie für jeden Export einen neuen Ordner. Dort finden Sie Verilog, VHDL und die Schnittstellenbeschreibung `export.json`. Der letzte Befehl erzeugt für LP-02 und die Varianten A, B und C je ein Austauscharchiv. In EX-156-W7 liegen zwischen Anforderung und Annahme sieben Takte. Für C sind das die Flanken 30 und 37. Die Ausgangsdateien von Band 2 bleiben unverändert. Mit `--baseline` erhalten Sie stattdessen Archive für EX-128 mit zwei Wartezyklen. Die [Modellvergleiche](kern/options.json) aus der Professional-Analyse liegen als Daten bei. Für C spart der zweite Platz bei kurzem Fetch keinen Takt, bei langem Fetch 14 Takte.

## Was die Zahlen bedeuten

- **Rechenmodelle.** Bei EX-156 sind Taktfrequenzen und LUT-Grenze Vorgaben. Bei 600 LUTs bleibt P übrig. Bei 640 LUTs gewinnt Q nach der längsten Bearbeitungszeit. Für EX-172 modelliert eine Last von 20 fF einen zusätzlichen Impuls. Ändern Sie die Annahmen im jeweiligen Python-Programm.
- **Messung am Board.** Mit `python3 optimierung/board.py` werten Sie [zwei Aufzeichnungen des Filters](optimierung/arty/monitor/) und [zwei zum Enable](optimierung/arty/enable/) aus. Die Daten stammen vom Arty A7-100T. Die Leistung ist aus getrennten Strom- und Spannungsmittelwerten desselben Zeitfensters geschätzt. Prüfen Sie die Kontrollfenster, bevor Sie den Unterschied auf ein Nutzbyte beziehen.
- **Takt und Fläche.** [routing.py](optimierung/routing.py) wertet zwölf gespeicherte Implementierungen aus. [dse_run.py](optimierung/dse_run.py) prüft für EX-219 und EX-220 die acht erzeugten Schaltungen und ihre Vektoren gegen [exploration.json](optimierung/exploration.json). Bei 70 MHz und drei Startwerten bleiben R, PS, RS und PRS auf der Pareto-Front.
- **Archivsystem.** [Die Busspuren](optimierung/traces/) gehören zum Einzelauftrag mit 576 Byte. Die Software braucht 52 480 ns, die DMA-Variante 10 080 ns. `python3 check.py EX-222-D2` prüft zusätzlich die gespeicherten RTL-Daten für 27 Blöcke, fünf Fehlerfälle und 18 Implementierungen sowie die Phasentabellen. [station.sv](archivsystem/station.sv) zeigt die Verschaltung. Die [Taktanleitung](../taktdomaenen/README.md) beschreibt den unabhängigen Nachbau der 120 Austauscharchive.

## Einen neuen Entwurfsraumlauf starten

Der erste Befehl wertet die Daten des Buches aus. Für den zweiten brauchen Sie zusätzlich zum .NET SDK die OSS CAD Suite mit Icarus Verilog, GHDL, Yosys und nextpnr-ecp5. Ersetzen Sie `OSS_CAD_SUITE` durch den Installationsordner mit dem Unterordner `bin/`. Das Ausgabeverzeichnis muss neu sein.

```sh
python3 optimierung/dse_run.py
python3 optimierung/dse_run.py --suite OSS_CAD_SUITE --out .work/fft
```

Jede der acht Varianten durchläuft 812 Zustände in der nativen Simulation und in beiden HDL-Simulatoren. Danach folgen Synthese und drei Platzierungen mit Verdrahtung pro Variante. Vergleichen Sie die neue Datei `.work/fft/exploration.json` mit der Vorlage. Werkzeugversionen können die Platzierung ändern. Die Werte gelten für den untersuchten Ausschnitt des ECP5 mit seinen Randregistern.

## Wegweiser nach Buchkennung

Mehrere Abschnitte verwenden dasselbe Modell. Die Spalte Python verlinkt den Quelltext. Starten Sie das jeweilige Programm in seinem Ordner oder verwenden Sie `python3 check.py` mit der Kennung. Im [Gesamtverzeichnis](../BEISPIELE.md) finden Sie auch die Beispiele der ersten beiden Bände. Für Code, Daten und Texte gelten die [Lizenzangaben](../LICENSE.md).

| Kennung | Abschnitt und Thema | Python | C# HDL und Projekte |
| --- | --- | --- | --- |
| EX-147 | 3.1.1 · Arbeitsfenster einer Präfixsumme | [core](kern/core.py) | – |
| EX-148 | 3.2.1 · Abhängigkeiten zwischen Load, Add und Branch | [core](kern/core.py) | – |
| EX-149 | 3.3.1 · Zeitplan mit und ohne Weiterleitung | [pipeline](kern/pipeline.py) | – |
| EX-150 | 3.4.1 · Portkonflikt und Speicherwartezeit | [pipeline](kern/pipeline.py) | – |
| EX-151 | 3.5.1 · Stufenschnitt und Sprungauflösung | [pipeline](kern/pipeline.py) | – |
| EX-152 | 3.6.1 · Vom Abruf direkt zur Ausführung | [serial](kern/serial.py) | [Exchange](kern/Exchange.csproj) |
| EX-153 | 3.6.2 · Vom Datentransfer direkt zum Abschluss | [serial](kern/serial.py) | [Exchange](kern/Exchange.csproj) |
| EX-154 | 3.7.1 · Vorhersage für die kombinierte Variante | [serial](kern/serial.py) | [Exchange](kern/Exchange.csproj) |
| EX-155 | 3.8.1 · Zwei Quellen an einem Speicherport | [port](kern/port.py), [fair_share](optimierung/fair_share.py) | [Exchange](kern/Exchange.csproj), [Operands](../taktdomaenen/Operands/Hardware.cs) |
| EX-156 | 3.9.1 · Varianten unter einem Flächenlimit | [core](kern/core.py), [limits](optimierung/limits.py), [routing](optimierung/routing.py) | [Exchange](kern/Exchange.csproj) |
| EX-157 | 3.10.1 · Ein durchlässiger Puffer | [flow](optimierung/flow.py), [buffer_trace](optimierung/buffer_trace.py) | [Bypass](schaltungen/Bypass/Bypass.cs), [Registered](schaltungen/Registered/Registered.cs) |
| EX-158 | 3.10.2 · Eine späte Entscheidung vorwegnehmen | [flow](optimierung/flow.py) | – |
| EX-159 | 3.11.1 · Vom Einzelauftrag zum laufenden Strom | [flow](optimierung/flow.py) | – |
| EX-160 | 3.11.2 · Drei laufende Summen | [flow](optimierung/flow.py) | – |
| EX-161 | 3.12.1 · Ein Register über eine Rechenstufe verschieben | [flow](optimierung/flow.py) | – |
| EX-162 | 3.12.2 · Zwei Frequenzen für dieselbe Schnittstelle | [flow](optimierung/flow.py), [timing_edges](optimierung/timing_edges.py) | – |
| EX-163 | 3.13.1 · Zwei Produkte aus einem Multiplizierer | [area](optimierung/area.py) | [Shared](schaltungen/Shared/Shared.cs), [Parallel](schaltungen/Parallel/Parallel.cs) |
| EX-164 | 3.13.2 · Was der Eingangswähler kostet | [area](optimierung/area.py) | [Shared](schaltungen/Shared/Shared.cs), [Parallel](schaltungen/Parallel/Parallel.cs) |
| EX-165 | 3.14.1 · Einen Nullpunkt abziehen und verstärken | [area](optimierung/area.py) | – |
| EX-166 | 3.14.2 · Einen schmaleren Pfad begründen | [area](optimierung/area.py) | – |
| EX-167 | 3.15.1 · Drei Zugriffe auf vier Bänke verteilen | [area](optimierung/area.py), [ram](optimierung/ram.py) | [TableDeep](schaltungen/TableDeep/TableDeep.cs), [TableEight](schaltungen/TableEight/TableEight.cs) |
| EX-168 | 3.15.2 · Der volle Ringpuffer | [area](optimierung/area.py), [ram](optimierung/ram.py) | [TableForward](schaltungen/TableForward/TableForward.cs), [ClearEight](schaltungen/ClearEight/ClearEight.cs) |
| EX-169 | 3.16.1 · Vier Phasen und drei Kodierungen | [area](optimierung/area.py) | – |
| EX-170 | 3.16.2 · Wenn zwei Phasen zugleich gelten | [area](optimierung/area.py) | – |
| EX-171 | 3.17.1 · Bitwechsel im Steuerwerk zählen | [activity](optimierung/activity.py), [board](optimierung/board.py) | – |
| EX-172 | 3.17.2 · Was kostet ein kurzer Impuls? | [pulse](optimierung/pulse.py) | – |
| EX-173 | 3.18.1 · Ein Register mit Platz für genau ein Ergebnis | [enable_activity](optimierung/enable_activity.py) | – |
| EX-174 | 3.18.2 · Vor dem Rechenwerk Ruhe schaffen | [activity](optimierung/activity.py), [enable_activity](optimierung/enable_activity.py), [board](optimierung/board.py) | – |
| EX-175 | 3.19.1 · Eine Aktivitätsspur verdichten | [activity](optimierung/activity.py), [board](optimierung/board.py) | – |
| EX-176 | 3.19.2 · Früh fertig, früh in Ruhe | [activity](optimierung/activity.py), [fair_energy](optimierung/fair_energy.py) | – |
| EX-177 | 3.20.1 · Vier getrennte Messreihen | [signal_path](optimierung/signal_path.py), [polyphase](optimierung/polyphase.py) | [QuarterGate](schaltungen/QuarterGate/QuarterGate.cs), [FirF](schaltungen/FirF/FirF.cs) |
| EX-178 | 3.20.2 · Acht Architekturen für sechzehn Gewichte | [signal_path](optimierung/signal_path.py), [polyphase](optimierung/polyphase.py), [alias_lab](optimierung/alias_lab.py), [fir_vectors](optimierung/fir_vectors.py), [fir_burst](optimierung/fir_burst.py), [split](optimierung/split.py) | [FirA](schaltungen/FirA/FirA.cs), [FirD](schaltungen/FirD/FirD.cs), [FirF](schaltungen/FirF/FirF.cs), [FirSplit](schaltungen/FirSplit/FirSplit.cs) |
| LP-03 | 3.20.1 · Vier Kanäle mit gemeinsamem Filter | [signal_path](optimierung/signal_path.py), [polyphase](optimierung/polyphase.py), [alias_lab](optimierung/alias_lab.py), [fir_vectors](optimierung/fir_vectors.py), [fir_burst](optimierung/fir_burst.py), [split](optimierung/split.py) | [FirA](schaltungen/FirA/FirA.cs), [FirD](schaltungen/FirD/FirD.cs), [FirF](schaltungen/FirF/FirF.cs), [FirSplit](schaltungen/FirSplit/FirSplit.cs), [QuarterGate](schaltungen/QuarterGate/QuarterGate.cs) |
| EX-179 | 3.21.1 · Ein Quotientenbit pro Schritt | [signal_path](optimierung/signal_path.py) | – |
| EX-180 | 3.21.2 · Winkel aus Schieben und Addieren | [angles](optimierung/angles.py) | – |
| EX-181 | 3.22.1 · Ein Fenster wandert durch das Bild | [signal_path](optimierung/signal_path.py) | – |
| EX-182 | 3.22.2 · Zwei Pixel im selben Histogrammfach | [signal_path](optimierung/signal_path.py) | – |
| EX-183 | 3.23.1 · Eine Matrix wandert durch vier Zellen | [signal_path](optimierung/signal_path.py) | – |
| EX-184 | 3.23.2 · Vier Frequenzanteile ohne allgemeine Multiplikation | [signal_path](optimierung/signal_path.py) | – |
| EX-185 | 3.24.1 · Die Zeit bis zum nächsten Register | [timing_edges](optimierung/timing_edges.py), [routing](optimierung/routing.py) | [HalfCut](schaltungen/HalfCut/HalfCut.cs) |
| EX-186 | 3.24.2 · Zwölf Wege durch denselben FPGA-Typ | [routing](optimierung/routing.py) | – |
| EX-187 | 3.25.1 · Einen langen Leitungsabschnitt lokalisieren | [routing](optimierung/routing.py) | – |
| EX-188 | 3.25.2 · Eine Freigabe für zwei entfernte Gruppen | [floorplan](optimierung/floorplan.py) | – |
| EX-189 | 3.26.1 · Wie belastbar ist ein guter Seed? | [routing](optimierung/routing.py), [floorplan](optimierung/floorplan.py) | – |
| EX-190 | 3.26.2 · Eine synchrone Verbindung über die Platine | [timing_edges](optimierung/timing_edges.py) | – |
| EX-191 | 3.27.1 · Ein Korrekturwert gehört zum Auftrag | [offset](optimierung/offset.py) | – |
| EX-192 | 3.27.2 · Eine zweite Realisierung einsetzen | [offset](optimierung/offset.py) | – |
| EX-193 | 3.28.1 · Der Betrag der kleinsten Zahl | [family](optimierung/family.py) | [Magnitude](schaltungen/Magnitude/Magnitude.cs) |
| EX-194 | 3.28.2 · Wie viele Spuren passen in das Budget? | [family](optimierung/family.py) | – |
| EX-195 | 3.29.1 · Ein Prüfer für zwei Puffer | [family](optimierung/family.py), [fifo_proof](optimierung/fifo_proof.py) | [Bypass](schaltungen/Bypass/Bypass.cs), [Registered](schaltungen/Registered/Registered.cs) |
| EX-196 | 3.29.2 · Ein Fehler, den gleiche Daten verbergen | [family](optimierung/family.py), [fifo_proof](optimierung/fifo_proof.py), [fair_share](optimierung/fair_share.py) | – |
| EX-197 | 3.30.1 · Ein unbekannter Verbraucher | [probe](stereo/stereo-8/probe.py), [family](optimierung/family.py) | [Stereo 8/16](stereo/README.md) |
| EX-198 | 3.30.2 · Zwei Zeitbudgets für dieselbe Funktion | [family](optimierung/family.py), [timing_edges](optimierung/timing_edges.py) | – |
| EX-199 | 3.31.1 · Zwei Schnitte durch denselben Datenpfad | [pipeline](optimierung/pipeline.py), [pipe_lab](optimierung/pipe_lab.py) | [PipeFive](schaltungen/PipeFive/PipeFive.cs) |
| EX-200 | 3.31.2 · Der jüngste Schreiber entscheidet | [pipeline](optimierung/pipeline.py), [pipe_lab](optimierung/pipe_lab.py) | [PipeFive](schaltungen/PipeFive/PipeFive.cs) |
| EX-201 | 3.32.1 · Ein Zähler für das Schleifenende | [pipeline](optimierung/pipeline.py), [branch_lab](optimierung/branch_lab.py) | – |
| EX-202 | 3.32.2 · Eine verspätete Antwort nach dem Sprung | [pipeline](optimierung/pipeline.py), [branch_lab](optimierung/branch_lab.py) | – |
| EX-203 | 3.33.1 · Eine Quadratsumme auf RV32I | [processor](optimierung/processor.py) | – |
| EX-204 | 3.33.2 · Die Kosten einer Recheneinheit | [processor](optimierung/processor.py) | – |
| EX-205 | 3.34.1 · Zwei Felder streiten um einen Platz | [processor](optimierung/processor.py), [cache_lab](optimierung/cache_lab.py), [cache_archive](optimierung/cache_archive.py) | [CacheControl](schaltungen/CacheControl/CacheControl.cs) |
| EX-206 | 3.34.2 · Eine Zeile vorauslesen | [processor](optimierung/processor.py), [cache_lab](optimierung/cache_lab.py) | [CacheControl](schaltungen/CacheControl/CacheControl.cs) |
| EX-207 | 3.35.1 · Der Preis eines Archivblocks | [transport](optimierung/transport.py), [cache_archive](optimierung/cache_archive.py) | – |
| EX-208 | 3.35.2 · Ein Wechsel des Speicherbesitzers | [transport](optimierung/transport.py), [dma_owner](optimierung/dma_owner.py) | – |
| EX-209 | 3.36.1 · Eine Prüfsumme über den Archivblock | [transport](optimierung/transport.py) | – |
| EX-210 | 3.36.2 · Ein Vorrat für den Audiotakt | [transport](optimierung/transport.py) | – |
| EX-211 | 3.37.1 · Ein Block vom Eingang bis zur Entscheidung | [station](optimierung/station.py) | [FirF](schaltungen/FirF/FirF.cs) |
| EX-212 | 3.37.2 · Zwei Aufträge für dieselbe Station | [station](optimierung/station.py), [fair_share](optimierung/fair_share.py) | – |
| EX-213 | 3.38.1 · Ein Filter als Entwurfsraum | [design_space](optimierung/design_space.py) | – |
| EX-214 | 3.38.2 · Vom Parameter zum Prüfauftrag | [design_space](optimierung/design_space.py), [trial_grid](optimierung/trial_grid.py) | – |
| EX-215 | 3.39.1 · Die Pareto-Grenze bestimmen | [pareto](optimierung/pareto.py) | – |
| EX-216 | 3.39.2 · Wenn sich das Ziel ändert | [pareto](optimierung/pareto.py), [budget_search](optimierung/budget_search.py) | – |
| EX-217 | 3.40.1 · Vom Zeitfenster zu den Frequenzlinien | [fft64](optimierung/fft64.py), [spectrum_lab](optimierung/spectrum_lab.py) | – |
| EX-218 | 3.40.2 · Ein Schmetterling mit echter Drehung | [fft64](optimierung/fft64.py), [fft_memory](optimierung/fft_memory.py) | [Butterfly](schaltungen/Butterfly/Butterfly.cs) |
| EX-219 | 3.41.1 · Acht Varianten eines Schmetterlings | [dse_run](optimierung/dse_run.py) | [TrialO](schaltungen/TrialO/TrialO.cs), [TrialP](schaltungen/TrialP/TrialP.cs), [TrialR](schaltungen/TrialR/TrialR.cs), [TrialS](schaltungen/TrialS/TrialS.cs), [TrialPR](schaltungen/TrialPR/TrialPR.cs), [TrialPS](schaltungen/TrialPS/TrialPS.cs), [TrialRS](schaltungen/TrialRS/TrialRS.cs), [TrialPRS](schaltungen/TrialPRS/TrialPRS.cs) |
| EX-220 | 3.41.2 · Ein Ergebnis erneut verwenden | [dse_run](optimierung/dse_run.py) | – |
| EX-221 | 3.42.1 · Kann der Lehrkern die Kopie übernehmen? | [archive_system](optimierung/archive_system.py), [station](optimierung/station.py) | [FirF](schaltungen/FirF/FirF.cs) |
| EX-222 | 3.42.2 · Wann darf die DMA die Bank freigeben? | [archive_system](optimierung/archive_system.py), [dma_owner](optimierung/dma_owner.py), [audit](archivsystem/audit.py), [phases](../taktdomaenen/phases.py) | [ArchiveDma](schaltungen/ArchiveDma/ArchiveDma.cs), [Transfer](../taktdomaenen/README.md) |
| EX-156-W7 | 3.9.1 · Sieben Wartezyklen am Store | [core](kern/core.py), [limits](optimierung/limits.py), [routing](optimierung/routing.py) | [Exchange](kern/Exchange.csproj) |
| EX-222-D2 | 3.42.2 · Drei Blöcke in zwei Taktdomänen | [archive_system](optimierung/archive_system.py), [dma_owner](optimierung/dma_owner.py), [audit](archivsystem/audit.py), [phases](../taktdomaenen/phases.py) | [ArchiveDma](schaltungen/ArchiveDma/ArchiveDma.cs), [Transfer](../taktdomaenen/README.md) |
