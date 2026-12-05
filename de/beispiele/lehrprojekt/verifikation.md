# EX-015: Verifikationsplan und Hostregression für LP-01

Dieser Plan verknüpft die Anforderungen und Testfälle des [LP-01-Vertrags](konzept.md) mit wiederholbaren Prüfungen. Die aus `regression.py` gestarteten Programme sind gewöhnliche Python-Hostmodelle beziehungsweise Prüfungen solcher Modelle. Das Listing `regression.pseudo` ist ein nicht ausführbarer Ablaufplan. Weder der LP-01-Pseudocode noch eine C#-HDL-Implementierung wird durch die Regression ausgeführt; sie ist kein HDL-Simulations-, Synthese-, Timing-, CDC- oder Boardnachweis.

## Voraussetzungen und Prüfstrategie

Das geprüfte binäre Hostprofil verwendet acht Bit Eingangsdaten, einen Eintrags-Puffer, steigende aktive Flanken und synchronen aktiven Reset. Transferzählung setzt `reset=0` sowie `valid=ready=1` vor der Flanke voraus; Reset bricht den wartenden Eintrag koordiniert ab. Bei vollem Puffer und `out_ready=0` sind gültiger Ausgang und Daten zu halten. Bei gleichzeitigem Ausgangs- und Eingangstransfer wird der alte Ausgabewert zugestellt und das Komplement der neuen Eingabe gespeichert. Eine neu angenommene Eingabe kann nicht an derselben Flanke durchgereicht werden. Beobachtungen vor und nach einer Flanke sind fachliche Bezugspunkte der Hostfunktionen, keine vereinbarten Simulationsphasen eines späteren Werkzeugs.

Die Basisprüfung `pruefung.py` vergleicht die Zustandsfunktion mit einem getrennten Warteschlangenmodell für 1.048.576 binäre Einzelschritte und eine unabhängig angegebene Sechs-Flanken-Spur. `zusatzfaelle.py` ergänzt drei gerichtete Folgen mit unabhängig vorgegebenen Sollwerten. EX-011 bis EX-013 prüfen unter anderem eine zwölf Flanken lange Scoreboard-Spur, ausgewählte Eigenschaften und eine nachvollziehbare Fehlerdiagnose; EX-014 ergänzt einen engeren Ein-Bit-Modellvergleich. Die Prüfungen greifen auf getrennte Erwartungen zurück, können aber trotzdem eine gemeinsame Fehlannahme enthalten. Sie sind keine unabhängige fachliche Freigabe und führen keine der nicht ausführbaren Listingquellen aus.

Die drei ergänzenden Folgen beginnen jeweils mit dem explizit vorausgesetzten leeren Zustand `pending=0`, `data=00` und Reset 0. Sie sind keine Einschaltgarantie:

| Folge | Soll | Zweck |
| --- | --- | --- |
| `separate-values` | Eingaben `00`, `FF`, `12`; getrennte Ausgaben `FF`, `00`, `ED` | Insbesondere die tatsächliche Host-Ausgabe von `FF→00`, statt nur eines später abgebrochenen Eintrags. |
| `continuous-replace` | Eingaben `10`, `20`, `30`, `40`; Ausgaben `EF`, `DF`, `CF`, `BF` | Nach dem Füllen drei unmittelbar aufeinanderfolgende simultane Ausgangs- und Eingangstransfers. |
| `single-stall` | `A5→5A`, eine blockierte Flanke mit gehaltenem `34`, dann simultan `5A` aus und `34` ein, abschließend `CB` aus | Genau ein Stall sowie Annahme, Austausch und Ausgabe mit unabhängig vorgegebenem Soll. |

Zusammen umfassen diese drei Spuren **15 Flanken**. Mit `--inject-fault` überschreibt die vorhandene Stallmutation den wartenden Wert `5A` durch `CB`; die Zusatzprüfung erkennt die Abweichung in `single-stall` an Flanke 1.

## Zuordnung zu Anforderungen und geplanten Tests

| Anforderung | Konkrete Hostbelege und verbleibende Aussagegrenze |
| --- | --- |
| LP-R01: Komplement / genau ein Ergebnis, sofern nicht abgebrochen | Einzelübergänge für alle binären Eingangswörter; `separate-values` mit `00→FF`, `FF→00`, `12→ED`; EX-011 verfolgt zusätzlich Abbruch. Keine Aussage über alle möglichen langen Folgen oder HDL-Ausführung. |
| LP-R02: Reihenfolge, keine unerwünschte Duplikation/Verlust | EX-011 mit `ED`, `CB`, `FF`, `5A` und dokumentierten Abbrüchen; `continuous-replace` mit vier unterschiedlichen Ergebnissen. Die begrenzten Hostspuren beweisen nicht jede mögliche Ausführungsfolge. |
| LP-R03: Halten bei Stall | Einzelschrittumfang, `single-stall`, zwei Stallflanken in EX-011/EX-013 und aktivierte P-STALL-Prüfungen in EX-012; passende Stallmutationen werden erkannt. Keine Aussage über X/Z oder reale Beobachtungsphasen. |
| LP-R04: simultaner Austausch | EX-011 und `continuous-replace`; eine gezielte EX-011-Mutation verliert die neue Eingabe und wird erkannt. Zeitliche Realisierung im Zielwerkzeug ist offen. |
| LP-R05: Reset und Abbruch | Basisprüfung und EX-011 mit vollem Puffer, sichtbarem Ready/Valid und unterdrückten Transfers; Resetmutation wird erkannt. Physische Resetfreigabe und Partnerkoordination sind gesondert zu prüfen. |
| LP-R06: Mindestlatenz und möglicher Durchsatz | EX-011 prüft kein Durchreichen beim leeren Puffer; `continuous-replace` zeigt nach dem Füllen drei aufeinanderfolgende Flanken mit je einem Eingangs- und Ausgangstransfer. Keine Aussage über physisches Timing oder dauerhaft verfügbare Partner. |

| Test-ID | Ausgeführter Hostumfang | Offene Grenze |
| --- | --- | --- |
| LP-T01 | `separate-values`: `00→FF`, `FF→00`, `12→ED`, jeweils getrennt angenommen und ausgegeben. | Konkrete C#-HDL-Ausführung und weitere Zielprofile fehlen. |
| LP-T02 | EX-011/EX-013: mehrere Stallflanken, alter Wert und ausbleibende Transfers; gezielte Stallfehler. | Keine Annahme über X/Z, beliebige Stalldauer oder Hardwaretiming. |
| LP-T03 | EX-011: Reihenfolge, gleichzeitiger Austausch, Abbruchbilanz; weitere Folge `continuous-replace`. | Begrenzte Spuren ersetzen keine vollständige Sequenzprüfung. |
| LP-T04 | EX-011: Reset bei vollem und bereitem Puffer; keine Transfers; Resetmutation. | Koordination und physische Resetprüfung der angeschlossenen Partner offen. |
| LP-T05 | `continuous-replace`: vier unterschiedliche Eingaben, drei direkt aufeinanderfolgende Austausche, Ausgabe in Reihenfolge; Eingang erst nach einer Flanke ausgebbar. | Bei nicht bereitgestelltem Ausgang kein zugesicherter Fortschritt. |
| LP-T06 | Gerichtete Folgen ohne Stall, `single-stall`, EX-011/EX-013 mit zwei Stallflanken sowie Resetabbruch in EX-011. | Andere Stalldauern, unbekannte Werte und Simulatorbeobachtung bleiben zu untersuchen. |

LP-T01–T06 bezeichnen hier **Hostprüfungen und deren dokumentierte Grenzen**, keine vollständig abgeschlossenen HDL-Nachweise. Die Einzelschrittprüfung behandelt auch isolierte Eingabekombinationen, die für längere Folgen nur mit geeignetem Sendervertrag zulässig wären. Nicht alle denkbaren langen Transaktionsfolgen werden explizit enumeriert. EX-014 vergleicht lediglich ein abstrahiertes Ein-Bit-Modell mit Identitätszustandsrelation; seine Zählungen dürfen nicht auf den Acht-Bit-HDL-Entwurf übertragen werden.

## Reproduzierbarer Ablauf und erwartete Ergebnisse

Voraussetzung ist Python 3.9 oder neuer. Alle Befehle sind vom Buchprojekt aus ausführbar; die Regression startet Unterprogramme mit demselben Python-Interpreter. Sie prüft jeweils sowohl den tatsächlichen Exitcode als auch eine oder mehrere charakteristische Ausgabesignaturen; ein Timeout nach 60 Sekunden, ein Startfehler, ein falscher Exitcode oder eine fehlende Signatur macht die Regression fehlerhaft. Sie führt alle Prüfungen auch nach einem Fehler weiter und beendet sich nur bei vollständig erwarteten Ergebnissen mit Exitcode 0.

```sh
python3 beispiele/lehrprojekt/regression.py
python3 beispiele/lehrprojekt/regression.py --self-test-failure
```

Der Normalfall protokolliert **19/19** erwartete Ergebnisse und schließt mit `PASS: 19/19 regression checks; host models only`, Exitcode 0. Darunter sind sowohl normal erfolgreiche Teilprogramme als auch gezielte Fehlerläufe mit erwartetem Exitcode 1. Ein als `PASS` gemeldeter Mutationstest bedeutet nur, dass der betreffende Fehler wie erwartet erkannt wurde.

`--self-test-failure` verfälscht im Speicher ausschließlich eine erwartete Ausgabesignatur der Regression selbst. Obwohl der entsprechende Basis-Hostcheck regulär Exit 0 meldet, muss die Regression den fehlenden Marker erkennen, `FAIL: 1/19 regression checks; host models only` ausgeben und mit Exitcode 1 enden. Das prüft die Weitergabe eines unerwarteten Ergebnisses, ohne Dateien oder Prüflingsmodell zu ändern. Nicht jede mögliche Fehlfunktion der Regression ist dadurch getestet.

Die 19 Prüfungen setzen sich wie folgt zusammen:

- LP-01-Basis und gezielte Stallmutation: 2.
- Drei Zusatzspuren und ihre Stallmutation: 2.
- EX-011: Normallauf und vier Mutationen für Stall, Reset, Austausch, Durchreichen: 5.
- EX-012: Normallauf, zwei Mutationen und ausdrücklich erfolgreiche Coverage-Lückendemonstration: 4.
- EX-013: korrigierte Spur und Stallmutation: 2.
- EX-014: vollständiger endlicher Vergleich, Mutation sowie begrenzte Mutationssuchen bis Tiefe 1 und 2: 4. Der Tiefe-1-Lauf beendet sich erwartungsgemäß mit Exit 0, obwohl der Fehler bei Tiefe 2 gefunden wird; er beweist keine unbeschränkte Äquivalenz.

Eine Ausgabe belegt nur einen tatsächlich ausgeführten Lauf der konkreten Quelldateien und Umgebung. Für spätere produktbezogene Tests sind Quell- und Profilstand, API, Zeit- und Wertvertrag, Werkzeugversionen, Stimulus, Beobachtungsphase, erwartete und tatsächliche Resultate sowie Zielkonfiguration gesondert zu dokumentieren. Verifikation von HDL, Synthese, Timing, CDC/RDC und Boardfunktion bleiben offene eigenständige Aufgaben.
