# EX-031: Ein durchgängiges digitales Lehrsystem

EX-031 erweitert den LP-01-Vertrag ausdrücklich um eine Warteschlange für zwei Ergebniswörter. Es ist ein neuer didaktischer Vertrag und ersetzt nicht die Eintragsfassung von LP-01. Ein binäres Python-Hostmodell mit zwei Ringspeicherplätzen, eine separat geführte Referenzwarteschlange und eine von Hand angegebene Sollspur prüfen einen endlichen Ablauf. `system.pseudo` ist nicht ausführbarer Pseudocode, kein C#-HDL-Listing. Die optionale Außenwelt mit analogem Eingang und zweitem Takt ist eine **geplante Systemgrenze**, kein ausgeführter Teil dieses Modells; EX-030 ist ein eigenständiges ideales Wandlerbeispiel, keine hier verbundene ADC-Implementierung.

## Systemvertrag

Das System nimmt acht Bit breite Eingaben über `in_valid/in_ready/in_data` an, invertiert die acht Bits mit XOR `FF` und stellt Ergebnisse in Annahmereihenfolge über `out_valid/out_ready/out_data` bereit. Eingangs- und Ausgangsport sowie beide Speicherplätze verwenden einen gemeinsamen Takt mit steigender Flanke; vor der Flanke liegen binäre stabile Werte vor. Der Puffer startet hier leer, ohne dass damit ein reales Einschaltverhalten behauptet wird.

Vor einer Flanke gilt `out_valid = (count > 0)`; der älteste Eintrag ist nur bei gültigem Ausgang sinnvoll. `in_ready = (count < 2) OR out_ready` erlaubt auch bei vollem Puffer eine neue Eingabe, falls an dieser Flanke gleichzeitig der alte Kopf ausgegeben wird. Ein Transfer zählt nur bei `reset=0` und gültigem `valid` und `ready`. Die Entscheidungen beziehen sich auf Werte **vor** der Flanke; Zustand und Pufferinhalt in der Tabelle gelten **nach** der Flanke. Ein leerer Puffer hat keinen kombinatorischen Durchgriff. Bei blockiertem Ausgang bleiben `out_valid` und der älteste Wert stabil. Der Sender hält seine gültige, nicht angenommene Eingabe bis zur Annahme stabil, außer ein gemeinsam behandelter Reset bricht sie ab.

Synchroner aktiver Reset hat Vorrang, unterdrückt beide Transferzählungen und verwirft alle wartenden Ergebnisse. Die angeschlossenen Partner müssen Abbrüche koordiniert behandeln. Dieses Beispiel legt keinen asynchronen Reset oder sein physisches Freigabeverhalten fest.

## Von Hand hergeleitete Sollspur

Alle Daten sind hexadezimal, `--` bedeutet ungültige Ausgangsdaten; der Pufferinhalt steht nach der Flanke in Ausgabereihenfolge. `I/O` sind tatsächlich gezählte Ein-/Ausgangstransfers.

| Flanke | reset | in_valid / in_data | out_ready | in_ready | out_valid / out_data | I / O | Puffer danach |
| ---: | ---: | --- | ---: | ---: | --- | --- | --- |
| 0 | 1 | 1 / 10 | 1 | 1 | 0 / -- | 0 / 0 | [] |
| 1 | 0 | 1 / 12 | 0 | 1 | 0 / -- | 1 / 0 | [ED] |
| 2 | 0 | 1 / 34 | 0 | 1 | 1 / ED | 1 / 0 | [ED, CB] |
| 3 | 0 | 1 / 56 | 0 | 0 | 1 / ED | 0 / 0 | [ED, CB] |
| 4 | 0 | 1 / 56 | 0 | 0 | 1 / ED | 0 / 0 | [ED, CB] |
| 5 | 0 | 1 / 56 | 1 | 1 | 1 / ED | 1 / 1 | [CB, A9] |
| 6 | 0 | 1 / 78 | 1 | 1 | 1 / CB | 1 / 1 | [A9, 87] |
| 7 | 1 | 1 / 9A | 1 | 1 | 1 / A9 | 0 / 0 | [] |
| 8 | 0 | 1 / A5 | 1 | 1 | 0 / -- | 1 / 0 | [5A] |
| 9 | 0 | 0 / 00 | 1 | 1 | 1 / 5A | 0 / 1 | [] |

Die angenommenen Eingaben sind `[12, 34, 56, 78, A5]`; ausgeliefert werden `[ED, CB, 5A]`, während der Reset `[A9, 87]` abbricht. An Flanke 7 sind beide Valid-/Ready-Paare sichtbar aktiv, trotzdem zählt kein Transfer. An Flanke 8 zeigt der leere Ausgang, dass die gerade angenommene Eingabe nicht durchgereicht wird.

Das Hostmodell verwendet zwei Slots und einen Ringzeiger, das Scoreboard dagegen eine eigenständige FIFO-Liste der erwarteten Ergebnisse. Es prüft Halteverhalten, Transferentscheidungen, Reihenfolge, Belegung, Abbruch und die festgelegte Tabelle. Diese begrenzte Spur beweist keine Eigenschaften über alle möglichen Eingabefolgen. Fortschritt erfordert ein hinreichend häufig bereites Gegenüber sowie einen Vertrag darüber, wie Resetabbrüche behandelt werden; dauerndes `out_ready=0` erzwingt keine Auslieferung.

## Fiktiver Timingfall und geplanter EDA-Ablauf

Für **einen hypothetischen** Register-zu-Register-Pfad gilt ein frei gewähltes Budget von 8 ns, mit angenommenen 1 ns Clock-to-Q, 5 ns Datenpfad und 1 ns Setup. Die Summe beträgt 7 ns, der rechnerische Slack 8−7 = **+1 ns**. Taktversatz und Unsicherheit sind hier null angenommen; Hold, andere Pfade, tatsächliche Taktverteilung und Betriebsecken sind nicht betrachtet. Der Hostcheck rechnet exakt in Pikosekunden und vergleicht `(7000, 1000)` als `(Gesamt, Slack)` mit Sollwerten. Keine der angenommenen Verzögerungen wurde einer Hardwarebibliothek, einem Tool oder diesem Modell entnommen. Eine positive Zahl für diesen Pfad ist keine reale Timingfreigabe.

Für ein zukünftiges konkretes System wären getrennt zu planen und nach Ausführung zu dokumentieren:

1. Spezifikation, Reset-, Schnittstellen-, Speicher- und Umgebungsvertrag sowie ihre Versionen; bei einer fremden Takt- oder Analogquelle ein eigenständiger Übergabe- und CDC-/RDC-Vertrag.
2. Ausführbare C#-HDL-Implementierung und Testbench mit identifizierten Parametern, Stimuli, Beobachtungsphasen und Sollwerten; funktionale Simulation einschließlich Rückstau, Reset und simultanem Austausch.
3. Tatsächlicher Export und Synthese mit konkretem Ziel, Werkzeug-, Zell-/Speicherbibliotheks- und Constraintstand; Warnungen, Speicherabbildung, Ressourcen und erhaltener Struktur prüfen.
4. Echte STA für alle relevanten Setup-/Hold-Pfade und Betriebsarten, Taktunsicherheit und Constraints einschließlich begründeter Ausnahmen; danach gegebenenfalls Platzierung, physische Prüfungen und zielabhängige Tests.
5. Bei einer neu definierten Fremdtakt- oder Analoggrenze passende Modelle, strukturelle CDC-/RDC-Analyse und physische Nachweise; EX-031 enthält keine solche Übergangsschaltung und erteilt keine CDC-Sicherheitsfreigabe.

Diese Schritte sind **noch nicht ausgeführt**. Der gezeigte Python-Lauf und die Rechenaufgabe sind keine Nachweise für HDL, Export, Synthese, echte STA, physische Implementierung, Analogverhalten oder Hardware.

## Ausführen und Fehlerfälle

Python 3 mit Standardbibliothek genügt. Vom Buchverzeichnis aus:

```sh
python3 beispiele/gesamtsystem/pruefe.py
python3 beispiele/gesamtsystem/pruefe.py --defekt stall
python3 beispiele/gesamtsystem/pruefe.py --defekt reset
python3 beispiele/gesamtsystem/pruefe.py --defekt austausch
python3 beispiele/gesamtsystem/pruefe.py --defekt timing
```

Der Normallauf endet mit `PASS: EX-031 bounded host system and illustrative arithmetic; host model only`, Exitcode 0. `stall` überschreibt einen blockierten Kopf und wird ab Flanke 3 erkannt. `reset` ignoriert Reset und wird an Flanke 0 erkannt. `austausch` verliert beim Austausch des vollen Puffers die neue Eingabe und wird an Flanke 5 erkannt. `timing` ersetzt den angenommenen Datenpfad durch 7 ns; der rechnerische Gesamtwert 9 ns und Slack −1 ns weichen vom Soll ab. Alle vier Fehlerläufe enden mit Exitcode 1; ungültige Aufrufoptionen liefern Exitcode 2. Die Mutationen wirken ausschließlich im Speicher des Prüfprozesses.
