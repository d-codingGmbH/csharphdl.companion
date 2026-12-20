# EX-197 · Stereopaare mit C# HDL verarbeiten

Das Modul `Book.EX197.Stereo` bildet die Beträge zweier vorzeichenbehafteter Messwerte. Die linke Spur belegt die unteren Bits, die rechte die oberen. Beide Werte durchlaufen gemeinsam zwei Pufferstufen. Ohne Stau übernimmt die Senke das Paar zwei Takte nach der Annahme.

| Projekt | Bits je Spur | Breite von `Data` und `Value` | Größter Betrag |
| --- | ---: | ---: | ---: |
| `stereo-8/` | 8 | 16 Bit | 128 |
| `stereo-16/` | 16 | 32 Bit | 32768 |

## Voraussetzungen

Sie brauchen das .NET 10 SDK (getestet mit 10.0.403) und Python ab 3.10. Die Python-Prüfung verwendet nur die Standardbibliothek. Für die folgenden Schritte sind keine externen EDA-Werkzeuge erforderlich.

Behalten Sie die Verzeichnisstruktur ab dieser README bei. Beide Projekte sind in diesem Ordner vollständig enthalten. Die Datei `NuGet.Config` weist ausschließlich `Book.Stereo` der lokalen Quelle `pakete/` zu. Dort liegt `Book.Stereo.1.0.0.nupkg`. Die neun SDK- und Systempakete bezieht NuGet von [nuget.org](https://www.nuget.org/). Für die erste Wiederherstellung benötigen Sie eine Internetverbindung, sofern die Pakete noch nicht im Cache liegen.

Im Abschnitt `files` von `manifest.json` finden Sie die SHA-256-Prüfsummen der gelieferten Dateien. Vergleichen Sie diese bei Bedarf vor dem ersten Build mit Ihren lokalen Dateien.

## Eine Variante ausführen

Öffnen Sie ein Terminal im Ordner `stereo-8/` oder `stereo-16/`. Verwenden Sie für den ersten Lauf ein Projekt ohne vorhandenes Ausgabeverzeichnis `output/`. Führen Sie dort die vier Befehle der Reihe nach aus.

```sh
dotnet restore Consumer.csproj --locked-mode
dotnet build Consumer.csproj --no-restore
dotnet run --no-build -- stimuli.json output
python3 check.py output
```

Der erste Befehl prüft die Paketauflösung gegen `packages.lock.json`. Beim Build wählt `StereoWidth` in `Consumer.csproj` die passende Modulquelle aus dem Paket. `Program.cs` simuliert das Modul mit den Eingaben aus `stimuli.json` und erzeugt die HDL-Dateien. Für die zweite Variante wechseln Sie in den anderen Projektordner und wiederholen die vier Befehle.

## Die Ausgabe lesen

`check.py` vergleicht den nativen Portverlauf mit dem Modell in `probe.py`. In `output/frames.json` stehen je Flanke zwei Beobachtungen, unmittelbar davor und nach dem Einschwingen. Die Tabelle im Terminal nennt die Flankennummer und beide Beträge für jede tatsächliche Ausgabe. Eine Übergabe zählt, wenn vor der steigenden Flanke `OutValid` und `OutReady` gesetzt sind. An Flanke 18 verwirft der synchrone Reset zwei ausstehende Paare.

Prüfen Sie die Zeile für Flanke 28. Beide Spuren führen den Betrag des kleinsten Zweierkomplementwerts. Bei acht Bit wird aus −128 der vorzeichenlose Wert 128, bei sechzehn Bit aus −32768 der Wert 32768. Im Projekt `stereo-8/` endet die Ausgabe mit

```text
PASS Stereo8 frames=64 transfers=15
```

Im Projekt `stereo-16/` endet sie mit

```text
PASS Stereo16 frames=64 transfers=15
```

Für die Exporte in `output/verilog/rtl/` und `output/vhdl/rtl/` prüft das Skript die Schnittstellenangaben, die Dateiliste und die SHA-256-Prüfsummen anhand von `output/export.json`. Es simuliert die exportierten Beschreibungen nicht. Aussagen zu Taktfrequenz, Platzbedarf oder Verhalten auf einer Baugruppe erfordern eigene Versuche.

## Eine unzulässige Breite erproben

Führen Sie im bereits wiederhergestellten Projekt diese Gegenprobe aus.

```sh
dotnet build Consumer.csproj --no-restore -p:StereoWidth=12
```

Der Build muss mit `STEREO001` abbrechen. Die Überschreibung gilt nur für diesen Aufruf. Der reguläre Build verwendet wieder die im Projekt hinterlegte Breite.

## Lizenzen

© 2026 d-coding GmbH. Der eigene Code und die Beispieldaten stehen unter der [MIT-Lizenz](MIT.txt). Für diese Anleitung gilt [CC BY 4.0](CC-BY-4.0.txt). Für die von NuGet bezogenen Fremdpakete gelten die jeweiligen Paketlizenzen.
