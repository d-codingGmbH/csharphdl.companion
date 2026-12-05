# Lehrprojekt LP-01: Messwertstation – Architekturvertrag E0

Dies ist eine fachliche Planung für das durchgehende Lehrprojekt. Die hier beschriebenen Gleichungen und Tabellen sind ein Modellvertrag, weder ausführbare C#-HDL-Syntax noch ein tatsächlich durchgeführter HDL-, Synthese-, Timing- oder Hardwaretest. Eine spätere Implementierung wird in einer getrennten Projektetappe erstellt und gegen eine versionierte API und die festgelegte Beobachtungsphase geprüft.

## Zweck und Grenzen

LP-01 verarbeitet pro Transaktion ein acht Bit breites digitales Messwort. Die Basisstufe invertiert alle acht Bits und hält das Ergebnis in einem Eintrag, bis der Empfänger es annimmt. Sie ist ein didaktischer Datenpfad, keine Aussage über analoge Sensorqualität, Kalibrierung, Einheiten oder physische Messgenauigkeit. Die Basis hat eine gemeinsame steigende Taktflanke und einen synchronen, aktiv-hohen Reset; jedes Signal ist binär und an der betrachteten Flanke stabil. X/Z, gleichzeitiger Signalwechsel zur Flanke und konkrete physische Timinggrenzen liegen außerhalb von E0.

## Schnittstellen

| ID | Richtung und Breite | Vertrag |
| --- | --- | --- |
| IF-01 | Eingang `in_valid` (1), `in_data` (8), Ausgang `in_ready` (1) | Eingangstransfer an einer aktiven Flanke genau bei `reset=0 && in_valid=1 && in_ready=1`. `in_data` ist unsigned ein Bitmuster; beim invertierenden Basisoperator spielt signed/unsigned keine Rolle. |
| IF-02 | Ausgang `out_valid` (1), `out_data` (8), Eingang `out_ready` (1) | Ausgangstransfer an einer aktiven Flanke genau bei `reset=0 && out_valid=1 && out_ready=1`. `out_data` ist nur gültig, wenn `out_valid=1`; bei `out_valid=0` ist sein Wert durch den Vertrag nicht festgelegt. |
| IF-03 | Eingänge `clock`, `reset` (je 1) | Gemeinsame steigende Flanke; Reset=1 setzt den Gültigkeitszustand an dieser Flanke auf leer und bricht einen wartenden Datensatz ab. Auf dieser Flanke werden keine Eingangs- oder Ausgangstransfers gezählt, auch wenn `ready` und `valid` vor der Flanke 1 zeigen. |

Sender und Empfänger kennen denselben Reset- und Abbruchvertrag. Die konkreten Teilnehmer setzen Reset koordiniert ein oder verwenden eine separat festgelegte Abbruchmeldung; LP-01 besitzt keine solche Leitung und garantiert allein keine Benachrichtigung. Eine abgebrochene Transaktion gilt nicht als zugestellt, eine Wiederholung muss die Umgebung vereinbaren. Es gibt keine autonome Fehler- oder Wiederholungsanzeige.

Der Sender hält `in_valid` und `in_data` bei ausstehender, nicht angenommener Eingabe bis zur Annahme stabil, außer wenn der abgestimmte Reset die Transaktion abbricht. Ein Sender darf `in_valid` nicht kombinatorisch aus `in_ready` bilden. Der Empfänger darf `out_ready` für dieses Basisprofil nicht kombinatorisch aus `in_valid` oder `in_ready` bilden. `out_valid` hängt nicht kombinatorisch von `out_ready` ab; die festgelegte kombinatorische Abhängigkeit `out_ready → in_ready` muss bei der Zusammenschaltung untersucht werden, um Schleifen und unzulässige Timingpfade zu vermeiden.

## Anforderungen und Zustandsfunktion

- **LP-R01:** Eine akzeptierte Eingabe `x` erzeugt genau ein Pufferergebnis `x XOR FF` (acht Bit), sofern sie nicht durch Reset abgebrochen wird. Die spätere Ausgangsannahme setzt voraus, dass der Empfänger an einer folgenden Flanke bereit ist; ohne diese Bereitschaft kann das Ergebnis unbegrenzt warten.
- **LP-R02:** Die Station bewahrt Reihenfolge, ohne unbeabsichtigt zu duplizieren oder zu verlieren. Resetabbruch ist ausdrücklich ausgenommen und muss dem Partner nach dessen Protokoll bekannt sein.
- **LP-R03:** Bei belegtem Puffer und `out_ready=0` bleiben `out_valid=1` und `out_data` stabil; keine weitere Eingabe wird angenommen, solange der Stall besteht und kein Reset wirkt.
- **LP-R04:** Ausgabeannahme und neue Eingabeannahme in derselben Flanke sind zulässig; der neue Wert ersetzt den alten, ohne eine leere Zwischenflanke zu verlangen.
- **LP-R05:** Reset hat Priorität, leert den Puffer an der Flanke und zählt dabei keinen Transfer. Das Datenregister muss nicht zurückgesetzt werden und ist bei leerem Puffer nicht als gültiges Ergebnis zu interpretieren.
- **LP-R06:** Unter dauerhaft gültigen Eingaben, dauerhaft bereitem Ausgang und ohne Reset ist nach dem Füllen ein Datensatz je aktiver Flanke möglich. Latenz wird von der Eingangsannahme bis zur Ausgangsannahme gezählt: mindestens ein Taktintervall; Rückstau kann sie verlängern.

Zustand: `pending` (1 Bit) und `data` (8 Bit). Stabile Ausgangsfunktion: `out_valid = pending`, `out_data = data`, `in_ready = !pending || out_ready`. Das Datenwort wird bei `pending=0` nicht interpretiert. Werte beziehen sich auf den Zustand vor der betrachteten Flanke. `accept_in` und `accept_out` sind die oben definierten, durch `reset=0` qualifizierten Transferereignisse.

| Reset | pending | out_ready | in_valid | accept_in / accept_out | Zustand nach der Flanke |
| --- | --- | --- | --- | --- | --- |
| 1 | beliebig | beliebig | beliebig | 0 / 0 | pending=0; data bleibt erhalten |
| 0 | 0 | beliebig | 0 | 0 / 0 | pending=0; data bleibt erhalten |
| 0 | 0 | beliebig | 1 | 1 / 0 | pending=1; data=in_data XOR FF |
| 0 | 1 | 0 | beliebig | 0 / 0 | pending=1; data bleibt erhalten |
| 0 | 1 | 1 | 0 | 0 / 1 | pending=0; data bleibt erhalten |
| 0 | 1 | 1 | 1 | 1 / 1 | pending=1; data=in_data XOR FF |

Bei leerem Puffer ist das Signal `out_ready` für die Eingangsannahme irrelevant. Im vollen und blockierten Puffer können beide `in_valid`-Werte vorkommen, der Sender hält bei `in_valid=1` seine Daten. Die Tabelle definiert ausschließlich binäre Fälle. Der bei Reset erhaltene Datenwert ist absichtlich nicht gültig. Vor dem ersten wirksamen Reset ist `pending` ohne zusätzliche Einschaltgarantie nicht vorausgesetzt; für die folgenden Spuren wird ein erfolgter Reset oder explizit `pending=0` als Ausgangsbedingung vereinbart.

## Unabhängig hergeleitete Sollspur

Ausgangszustand vor Flanke 0: `pending=1`, `data=A5`; angenommen ist eine zuvor vorhandene, noch nicht zugestellte Transaktion. Die Hexwörter bezeichnen acht Bits. Der Reset bei Flanke 0 bricht diese Transaktion und die gleichzeitig angebotene Eingabe gemäß Resetprotokoll ab. Das danach angebotene Wort `34` bleibt während beider Stallflanken bis zur Annahme unverändert.

| Flanke | reset | pending vorher | in_valid / in_data | out_ready | in_ready / out_valid vor Flanke | angenommener Ausgang | Zustand nach Flanke |
| ---: | ---: | ---: | --- | ---: | --- | --- | --- |
| 0 | 1 | 1 | 1 / 80 | 1 | 1 / 1 | keiner | pending=0, data=A5 |
| 1 | 0 | 0 | 1 / 12 | 0 | 1 / 0 | keiner | pending=1, data=ED |
| 2 | 0 | 1 | 1 / 34 | 0 | 0 / 1 | keiner | pending=1, data=ED |
| 3 | 0 | 1 | 1 / 34 | 0 | 0 / 1 | keiner | pending=1, data=ED |
| 4 | 0 | 1 | 1 / 34 | 1 | 1 / 1 | ED | pending=1, data=CB |
| 5 | 0 | 1 | 0 / beliebig | 1 | 1 / 1 | CB | pending=0 |

Herleitung: `12 XOR FF = ED` und `34 XOR FF = CB`. Flanke 0 zeigt den Resetvorrang: Trotz sichtbarer `in_ready=out_valid=1` zählen beide Transfers nicht. Flanken 2 und 3 widerlegen ein Modell, das das nicht angenommene neue Wort übernimmt: das alte Ausgangswort muss `ED` bleiben. Flanke 4 gibt `ED` aus und nimmt gleichzeitig `34` auf; Flanke 5 gibt `CB` aus. Bei leerem Puffer gibt es kein kombinatorisches Durchreichen von Eingabe zu Ausgabe: Ein neu angenommener Wert wird erst nach der Flanke im Puffer sichtbar und kann frühestens an einer späteren Flanke am Ausgang angenommen werden. Weder diese Werte noch diese Spur wurden in einem HDL-Werkzeug ausgeführt.

## Testplanung und Etappen

| Prüf-ID | Anforderung / IF | Unabhängiges Soll und Fehler, den der Fall unterscheidet |
| --- | --- | --- |
| LP-T01 | R01, IF-01/02 | 00→FF, FF→00, 12→ED, mit getrennten Eingangs- und Ausgangstransfers; invertierter Ergebniswert unabhängig herleiten. |
| LP-T02 | R03, IF-02 | Mehrere blockierte Flanken: pending/data halten, kein Eingangs-/Ausgangstransfer; erkennt Überschreiben bei Stall. |
| LP-T03 | R02/R04/R06 | Spur oben: ED gefolgt von CB, gleichzeitiger Austausch an Flanke 4, kein verlorener oder doppelter Transfer. |
| LP-T04 | R05, IF-03 | Reset bei vollem und bereitstehendem Puffer: beide Transferzähler unverändert, danach leer; erkennt Reset ohne Vorrang. |
| LP-T05 | R01–R06 | Bei dauerhaft bereit und gültig mehrere unterschiedliche Daten: nach Füllen jeweils ein Aus- und Eingangstransfer, Reihenfolge und eine Mindestlatenz prüfen. |
| LP-T06 | R01/R03 | 0, 1, mehrere Stallzyklen und Resetabbruch getrennt prüfen; Werte/valid nur zu definierten Beobachtungspunkten vergleichen. |

| Etappe | Spätere Entwicklung und Grundlage |
| --- | --- |
| E0 | Vorliegender Spezifikations- und Testplan, noch keine HDL-Implementierung. |
| E1 | RTL-Basis im Beispielunterverzeichnis und gegen freigegebenes API-/Zeitprofil überprüfte Pseudocode-Nachfolger; Zuordnung zu LP-R01–R06. |
| E2 | Selbstprüfende Testumgebung, Stimulus/Monitor/Scoreboard und gezielte Fehlerfälle; Ergebnisse nur bei tatsächlicher Ausführung. |
| E3 | Export, Synthese, Ziel-Constraints und Timing/FPGA-Weg mit konkretem Profil; Toolberichte und physische Grenzen getrennt. |
| E4 | Austauschbare Schnittstellen und Migrationsvarianten für vorhandene HDL; Protokoll und Verhalten konfigurationsbezogen vergleichen. |
| E5 | Speicher/FIFO, mehrere Taktdomänen mit CDC/RDC und Rückstau sowie zusätzliche Protokolle; Tiefe, Reihenfolge und Resetabbruch neu spezifizieren. |

Die Etappen bauen aufeinander auf und verändern gegebenenfalls den Vertrag. Eine FIFO-Erweiterung kann neue Kapazitäts- und Latenzregeln benötigen; ein CDC-Übergang erfordert geeignete Synchronisation, Resetfreigabe und gesonderte physische Nachweise. Das Einführen solcher Funktionen in der Planung behauptet weder ihre Implementierung noch ihre sichere Funktion.
