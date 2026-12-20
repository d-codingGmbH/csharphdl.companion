# C# HDL – Beispiele zu Band 1 bis 3

[Band 3 mit dem Vierkanalfilter LP-03](band-3/README.md) · [Projektmappe](Band-3.slnx) · [Zwei Taktdomänen](taktdomaenen/README.md)

[Zusatzversuche zu Datenpfaden, Speicher und Systemtakt](labor/README.md)

Suchen Sie die Kennung aus dem Buch im [Beispielverzeichnis](BEISPIELE.md). Die Hardware, Eingaben und Sollwerte gehören zur jeweiligen Aufgabe. LP-01 ist die Messwertstation, LP-02 der RV32I-Kern mit Bus, Traps und Anschluss an die Station.

## Einstieg in Band 1 und 2

Öffnen Sie diesen Ordner in VS Code oder die Datei [CSharpHDL.slnx](CSharpHDL.slnx) in Visual Studio 2026. Für die Beispiele brauchen Sie das .NET SDK 10.0.403 und Python ab 3.10. Unter Windows können Sie `py -3` für `python3` verwenden. Führen Sie die Befehle im Ordner `de/` aus.

NuGet stellt die Pakete der Community Edition 1.0.1 einschließlich der abhängigen Bibliotheken wieder her. Die [zentralen Paketversionen](beispiele/Directory.Packages.props) gelten für die gesamte Projektmappe. Standardquelle ist [nuget.org](https://www.nuget.org/). Die Adresse des alternativen Herstellerfeeds finden Sie auf der [Herstellerseite](https://www.d-coding.de/).

In den Hardwarebeispielen steht etwa `q + Hw.U<W3>(1)` für `Hw.Add(q, Hw.U<W3>(1))`. Bei der Subtraktion stehen `a - b` und `Hw.Subtract(a, b)` für dieselbe Operation. [EX-040](beispiele/werte-breiten/Hardware.cs) zeigt am selben Eingangspaar eine vier Bit breite und eine vor der Rechnung auf fünf Bit erweiterte Differenz. Die Operatoren `&`, `|`, `^` und `~` bilden bitweise Gatter. Lesen und Schreiben bleiben mit `Hw.Read`, `Hw.Q`, `Hw.Drive` und `Hw.Next` sichtbar. In einer Hardware-`for`-Schleife werden die benannten Methoden verwendet, weil der Compiler den Schleifenrumpf vor dem Entrollen prüft. Die [Quellen der Community-Pakete](https://github.com/d-codingGmbH/csharphdl.community) stehen unter Apache-2.0.

```sh
dotnet restore CSharpHDL.slnx
dotnet build CSharpHDL.slnx --no-restore
python3 beispiele/ide-arbeitsplatz/run.py --action all
```

Im Projekt `Counter` finden Sie die verknüpfte Hardwarequelle [Hardware.cs](beispiele/rtl-register/Hardware.cs). Nach zehn steigenden Flanken lautet die Zählfolge `0, 1, 2, 2, 3, 4, 5, 0, 0, 1`. Das Labor vergleicht 21 Werte, erkennt einen absichtlich zu frühen Umlauf und schreibt die Verilog- und VHDL-Exporte nach `beispiele/ide-arbeitsplatz/.work/`.

## Lernwege

| Buchstelle | Aufruf aus diesem Ordner |
| --- | --- |
| EX-001, Registertausch | `dotnet run --project beispiele/registertausch/Registertausch.csproj` |
| EX-007, Zähler | `python3 beispiele/csharp-hdl/check.py --id EX-007` |
| LP-01, Messwertstation | `python3 beispiele/csharp-hdl/check.py --id LP-01` |
| LP-02, Buchprogramm | `python3 beispiele/rv32i-kern/check.py --case book-program` |
| LP-02, Programmkorpus und Fehlervarianten | `python3 beispiele/rv32i-kern/check.py --controls` |
| LP-02, HDL-Simulation und Synthese | `python3 beispiele/rv32i-eda/check.py --tool-root OSS_CAD_SUITE` |

Für die EDA-Beispiele bezeichnet `OSS_CAD_SUITE` den entpackten Werkzeugordner der OSS CAD Suite vom 1. November 2026. Die README im jeweiligen Beispielordner nennt die Aufrufe für einzelne Modelle. Dateien mit der Endung `.pseudo` beschreiben die Entwurfsverträge des Buches.

[Lizenz und Quellenangabe](LICENSE.md)

## Vertiefungen aus Band 1 und 2

- [Fester Startabstand und Reset](beispiele/rtl-pipeline-entwurf/zeitplan-labor/README.md)
- [Takt- und Resetdomänen austauschen](beispiele/cdc-rdc/domaenen-labor/README.md)
- [Eine FIFO-Spur in drei Simulatoren wiedergeben](beispiele/testbench-reproduzierbarkeit/replay-labor/README.md)
- [Eine FIFO-Familie und eine typisierte VHDL-Grenze prüfen](beispiele/migration-vhdl/fifo-labor/README.md)
- [Elektrischen ADC-Eingang und Schaltentscheidung vergleichen](beispiele/mixed-signal-zeitvertrag/adc-labor/README.md)
