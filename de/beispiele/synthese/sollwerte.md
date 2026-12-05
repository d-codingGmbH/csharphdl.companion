# EX-017: Exportskizze und fiktiven Synthesebericht lesen

Das Beispiel zeigt eine **didaktische Skizze** der LP-01-Hardware für zwei Breiten. `export.pseudo` ist weder eine C#-HDL-Beschreibung noch das Ergebnis eines Exportwerkzeugs. `bericht.json` ist ein erfundener Bericht ohne Werkzeug und ohne Zielgerät; die dort verwendeten Diagnosecodes sind keine Meldungen eines konkreten Produkts. Kein HDL- oder Synthesewerkzeug wurde ausgeführt.

Die Skizze hat ein Zustandsbit `pending` und ein `WIDTH` Bit breites Datenregister. Die Funktion `out_valid = pending` zeigt einen gültigen Ausgang an; `out_data` gilt nur dann. Bei Reset wird `pending` an der steigenden Flanke auf null gesetzt, und beide durch `not reset` qualifizierten Transfers entfallen. Das Datenregister behält seinen Wert. Ein akzeptierter Eingang lädt die bitweise Inversion; bei gleichzeitigem Eingangs- und Ausgangstransfer ersetzt sie den vorherigen Wert. `in_ready = !pending || out_ready` enthält einen kombinatorischen Pfad vom Ausgangspartner zum Eingangspartner. Seine Einbindung und Zeitbedingungen müssen später geprüft werden.

Für die Skizze gilt `1 <= WIDTH <= 32`; in diesem Beispiel werden **nur 4 und 8** als gesonderte Fälle ausgewertet. Die Deklarationen ergeben `1 + WIDTH` logische Zustandsbits. Das ist kein Nachweis eines Syntheseergebnisses oder einer Belegung mit Flipflops, LUTs oder anderen Ressourcen: Optimierungen, Abbildung und Zielarchitektur sind offen.

| Fall | Unabhängig hergeleitete Erwartung |
| --- | --- |
| WIDTH=4 | 1 Zustandsbit für `pending` + 4 für `data` = 5 deklarierte Bits |
| WIDTH=8 | 1 Zustandsbit für `pending` + 8 für `data` = 9 deklarierte Bits |
| Beide | `COMBINATIONAL_READY_PATH` weist didaktisch auf den Pfad hin; `SYNCHRONOUS_VALID_RESET` beschreibt den synchronen Reset des Gültigkeitsbits. |

Der Hostcheck vergleicht die festen Fälle, die jeweils hergeleitete Zustandsbreite und die vereinbarte Liste der fiktiven Diagnosecodes. Er prüft weder, ob ein reales Werkzeug diese Diagnosen ausgeben würde, noch wertet er den Pseudocode aus. Er vergleicht auch nicht dessen Verhalten mit dem Vertrag. Der Hinweis zum Ready-Pfad ist eine vereinbarte Lehrdiagnose, keine allgemein verpflichtende Synthesewarnung. Bei einem echten Lauf sind tatsächliche Meldungen und Abnahmekriterien des verwendeten Werkzeugs zu prüfen.

Voraussetzung ist Python 3.9 oder neuer. Vom Buchprojekt aus:

```sh
python3 beispiele/synthese/pruefung.py
python3 beispiele/synthese/pruefung.py --inject-fault
```

| Lauf | Erwartete Ausgabe | Exitcode |
| --- | --- | --- |
| Bericht unverändert | `PASS: EX-017 fictional report matches expected cases; host check only` | 0 |
| Fehlerfall | `FAIL: width 8: diagnostic inventory mismatch; host check only` | 1 |

Der Fehlerfall entfernt die Ready-Diagnose für WIDTH=8 ausschließlich im Arbeitsspeicher und prüft so die Reaktion des Hostchecks auf eine fehlende Meldung. Dateien bleiben unverändert. Der Hostcheck beweist nicht, dass alle möglichen Fehler erkannt werden, und seine erfolgreiche Ausführung belegt weder funktionale Äquivalenz noch Synthese, Timing oder Hardwarefunktion. Diese erfordern später ein reales, versioniertes Sprach-, Werkzeug- und Zielprofil sowie geeignete unabhängige Nachweise.
