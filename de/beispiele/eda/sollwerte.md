# EX-016: Ein Manifest lesen und einen veralteten Eingang erkennen

Dieses Beispiel gehört zum Kapitel über die EDA-Kette. Es illustriert eine Eingangsprüfung für das Lehrprojekt LP-01, keine ausgeführte EDA-Kette. `manifest.json` ist ein versionierter didaktischer Prüfauftrag: Er enthält das erfundene Profil `conceptual-eda-1`, Revision 1, und die Konfiguration `lp01-e0-8bit`. Werkzeug, Werkzeugversion und Device sind ausdrücklich nicht festgelegt (`null`). Die vier Stufen sind `planned` und haben keine Ergebnisartefakte. Die Manifestversion ist keine Version von C# HDL oder eines EDA-Werkzeugs.

Das Manifest nennt zwei vorhandene Eingänge und die SHA-256-Prüfsummen ihrer vollständigen Dateibytes: die LP-01-RTL-Beschreibung `beispiele/lehrprojekt/basis.pseudo` und den Prüfplan `beispiele/lehrprojekt/verifikation.md`. Beide Dateien werden als Textmaterial geprüft; der Pseudocode wird dabei nicht ausgeführt. Die unabhängige Sollkonfiguration des Hostchecks nennt LP-01, Vertrag E0, acht Datenbits, steigende Flanke und synchronen aktiv-hohen Reset. Der Hostcheck verlangt exakt dieses Profil, diese Konfiguration, die definierten Rollen und Pfade sowie die vier geplanten Stufen. Er berechnet die Prüfsummen selbst aus den bekannten Dateien. Abweichende oder fehlende Eingänge, ein inkonsistentes Profil oder eine andere Konfiguration führen zur Fehlermeldung; ein angegebener Pfad wird nicht als Kommando ausgeführt.

Voraussetzung ist Python 3.9 oder neuer. Vom Buchprojekt aus:

```sh
python3 beispiele/eda/pruefung.py
python3 beispiele/eda/pruefung.py --inject-fault
```

| Fall | Unabhängig erwartetes Ergebnis | Exitcode |
| --- | --- | --- |
| Unveränderte Eingänge und Manifest gemäß obiger Identität | `PASS: EX-016 planned input identities match; host check only` | 0 |
| `--inject-fault` ersetzt den erwarteten Hash des Pseudocodes nur im Speicher durch 64 Nullen | `FAIL: pseudocode: SHA-256 mismatch; host check only` | 1 |

Der Fehlerfall verändert keine Datei. Der Normalfall belegt nur, dass die gelesenen Bytes mit den im Manifest stehenden Werten übereinstimmen und dessen hier festgelegte Identitäten passen. Ein Hashvergleich belegt weder fachliche Richtigkeit noch Herkunft oder Authentizität; wer Eingabe und Hash zugleich verändert, kann die Übereinstimmung wiederherstellen. Ändern sich Buchquellen absichtlich, muss die Änderung fachlich geprüft und die betroffene Manifestfassung bewusst aktualisiert werden. Ein einzelner Test des Fehlerpfads beweist nicht alle Fehlerbehandlungen.

Ein späterer, tatsächlich ausführbarer Arbeitsablauf benötigt ein reales, versioniertes Sprach-, Werkzeug- und Zielprofil, eine prüfbare Quellkonfiguration, geeignete Constraints und dokumentierte Ergebnisse jeder Stufe. Der vorliegende Lauf erzeugt keine Netzliste, keinen Timingbericht und keinen Bitstream. Er belegt weder C#-HDL-Simulation, Synthese, Timing-Abschluss noch Funktion auf einem Board. `ablauf.pseudo` beschreibt nur die Prüfidee; das separate Pythonprogramm ist der tatsächlich ausführbare Hostcheck.
