# EX-021: Eine Hostprüfkette und ihren Fehlerpfad nachvollziehen

Die Prüfkette führt fünf vorhandene, didaktische Python-Hostchecks des Buchprojekts seriell aus. Sie zeigt Stufenidentität, Diagnose, Abbruch und Rückgabestatus. Keiner der Checks übersetzt C# HDL, führt ein EDA- oder STA-Werkzeug aus oder prüft ein FPGA, eine Platine oder einen ASIC. Das Ergebnis ist kein Implementierungs- oder Sign-off-Nachweis.

## Voraussetzungen und Eingaben

Benötigt werden Python 3.9 oder neuer einschließlich Standardbibliothek, ein vollständig vorhandenes Buchprojekt mit den unten genannten Beispielverzeichnissen und die Möglichkeit, Python-Unterprozesse zu starten. Das Skript verwendet denselben Python-Interpreter wie der Aufruf, setzt für Kindprozesse das anhand des Skriptpfads ermittelte Buchprojekt als Arbeitsverzeichnis und benötigt weder Netzwerk noch herstellerspezifische Werkzeuge. Das Verhalten wurde nur in der tatsächlich verwendeten Umgebung geprüft; verschiedene Betriebssysteme und Ausführungsumgebungen können ihre Prozess- oder Zeitgrenzen unterschiedlich behandeln.

| Stufe | Ausgeführter Hostcheck | Prüfumfang |
| --- | --- | --- |
| EX-016 | `beispiele/eda/pruefung.py` | Identität der im didaktischen Manifest genannten Eingänge und des Planprofils. |
| EX-017 | `beispiele/synthese/pruefung.py` | Sollwerte und Diagnosen eines fiktiven Syntheseberichts. |
| EX-018 | `beispiele/timing/pruefung.py` | Vereinfachte Setup-/Hold-Rechnung und unabhängige Sollwerte. |
| EX-019 | `beispiele/fpga/pruefung.py` | Vollständigkeit und Konsistenz eines fiktiven Boardprofils. |
| EX-020 | `beispiele/asic/pruefung.py` | Inventar und Schnittstellenkonsistenz eines fiktiven Übergabeplans. |

Die konkreten Dateien, Sollwerte und Grenzen jeder Stufe stehen im jeweiligen `sollwerte.md`. Die Projektdateien müssen mit den Sollangaben der einzelnen Hostchecks zusammenpassen; insbesondere vergleicht EX-016 die Dateibytes zweier LP-01-Eingaben mit den im dortigen Manifest hinterlegten Prüfsummen. Die Kette verändert keine Eingabedateien und prüft keine nicht aufgeführten Werkzeuge oder Dateien.

Die Kette protokolliert weder die konkrete Python-Version noch den Stand oder die Prüfsumme sämtlicher Prüfprogramme und Eingaben. EX-016 prüft zwei von seinem Manifest bezeichnete Dateien, aber weder die Herkunft noch die Identität des Manifests selbst; das Manifest ist kein Beleg für den vollständigen Projektstand. Für einen nachvollziehbaren realen Prüfnachweis müssten unter anderem genaue Interpreterversion, Projekt- und Manifestversion, Identitäten sämtlicher Prüfprogramme und Eingaben, Ausführungsumgebung, Aufruf und vollständige Ergebnisse festgehalten und auf ihre Vertrauenswürdigkeit geprüft werden. Eine Versions- oder Hashangabe allein belegt keine inhaltliche Richtigkeit.

## Läufe und erwartete Ergebnisse

Vom Buchprojekt aus:

```sh
python3 beispiele/eda-regression/pruefung.py
python3 beispiele/eda-regression/pruefung.py --inject-fault
python3 beispiele/eda-regression/pruefung.py --self-test
```

| Lauf | Erwartete Beobachtung | Exitcode |
| --- | --- | --- |
| Normal | EX-016 bis EX-020 starten und bestehen in dieser Reihenfolge; abschließend `PASS: EX-021 five host checks completed; host checks only`. | 0 |
| `--inject-fault` | EX-016 und EX-017 bestehen; der bestehende In-Memory-Fehler von EX-018 verändert dessen Mindestverzögerung. EX-018 meldet die Abweichungen und endet mit 1; die Kette zeigt `STAGE EX-018 FAIL exit 1; host check only` und startet EX-019 und EX-020 nicht. | 1 |
| `--self-test` | Zwei getrennte Kindläufe prüfen Normalfall und Fehlerfall, einschließlich genauer Stufenfolge, Status und EX-018-Diagnosen; abschließend `PASS: EX-021 self-test verified normal run and failure propagation`. | 0 |

Die Fehleroption verändert nur die geladene EX-018-Fallkonfiguration im Speicher. Im Fehlerfall ist Exitcode 1 beabsichtigt; der gesonderte Selbsttest gibt 0 nur zurück, wenn diese Fehlerweitergabe einschließlich des Stopps tatsächlich wie beschrieben beobachtet wird. Ein fehlerhafter Selbsttest liefert 1. Ungültige oder widersprüchliche Aufrufoptionen führen durch die Argumentprüfung zu Exitcode 2.

Jeder eigentliche Hostcheck erhält höchstens 30 Sekunden. Ein Timeout, ein nicht startbarer Prozess oder ein anderer Rückgabewert als 0 beendet die Kette mit Status 1 und einer Stufendiagnose; die restlichen Checks werden nicht gestartet. Der Selbsttest begrenzt jeden seiner beiden Kettenläufe zusätzlich auf 160 Sekunden. Zeitgrenzen sind Ausführungsgrenzen dieses Beispiels, keine Laufzeitgarantien für reale Werkzeuge.

## Aussage und Grenzen

Die Kette bestätigt bei Erfolg lediglich, dass die fünf Hostchecks für die vorhandenen Eingaben und die aktuelle Python-Umgebung ohne Fehler zurückgekehrt sind. Sie prüft weder die Vollständigkeit einer realen EDA-Kette noch die Richtigkeit, Authentizität und physische Eignung aller Eingaben. Die beispielhaften Berichte, Profile und Übergaben bleiben fiktiv; ein bestandener Selbsttest beweist nicht die Behandlung aller denkbaren Fehler. Reale HDL-Simulation, Synthese, Timing, Programmierung, Boardtests und ASIC-Nachweise müssen mit eigenen Werkzeugen, konkreten Profilen und dokumentierten Ergebnissen erfolgen.
