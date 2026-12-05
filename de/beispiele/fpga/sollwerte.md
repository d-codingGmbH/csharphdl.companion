# EX-019: Ein fiktives FPGA-Boardprofil prüfen

Dieses Beispiel plant die spätere Zuordnung der acht Bit breiten Messwertstation LP-01 zu einem **erfundenen** Boardprofil. `boardprofil.json` ist keine Datei für ein konkretes FPGA-Werkzeug. `pruefung.py` prüft ausschließlich ihre formale Struktur und die festgelegten symbolischen Zuordnungen. `boardtest.pseudo` beschreibt mögliche Tests; es wurde kein FPGA synthetisiert, programmiert oder auf einer Platine getestet.

## Profil und Schnittstellenvertrag

Das Profil `demo-fpga-100mhz` nimmt zu Lehrzwecken einen Takt von 100 MHz beziehungsweise eine Periode von 10 ns und 3,3 V I/O an. Die Bezeichnung `LVCMOS33` dient als Beispiel für einen I/O-Standard. Baustein und Gehäuse sind unbekannt. Weder diese Bezeichnung noch die Spannung belegen, dass ein reales Gerät, eine Bank, die Versorgung oder ein Gegenüber sie unterstützt. Symbolische Pins wie `PIN_CLK` sind **keine Package-Pins** und dürfen nicht als reale Pinzuordnung benutzt werden.

Alle Richtungen gelten aus Sicht des FPGA. Die vollständige Liste umfasst 22 einzelne Anschlüsse:

| LP-01-Signal | Richtung | Symbolische Pins |
| --- | --- | --- |
| `clock`, `reset` | Eingang | `PIN_CLK`, `PIN_RESET` |
| `in_valid`, `in_data[0..7]` | Eingang | `PIN_IN_VALID`, `PIN_IN_DATA_0` bis `PIN_IN_DATA_7` |
| `in_ready` | Ausgang | `PIN_IN_READY` |
| `out_valid`, `out_data[0..7]` | Ausgang | `PIN_OUT_VALID`, `PIN_OUT_DATA_0` bis `PIN_OUT_DATA_7` |
| `out_ready` | Eingang | `PIN_OUT_READY` |

Das Lehrprofil nimmt eine gemeinsame steigende Taktflanke und einen synchronen, aktiv hohen Reset an. Eingangstransfer bedeutet an der Flanke `reset=0 && in_valid=1 && in_ready=1`; Ausgangstransfer bedeutet `reset=0 && out_valid=1 && out_ready=1`. Bei Reset wird ein wartendes Ergebnis abgebrochen, und an dieser Flanke zählt kein Transfer. Sender und Empfänger müssen den Abbruch koordinieren; LP-01 hat keine separate Abbruchleitung. `out_data` ist nur bei `out_valid=1` gültig und bleibt bei ausstehendem Ergebnis und `out_ready=0` stabil. Der Sender hält ein nicht angenommenes Eingabewort und `in_valid` stabil, sofern Reset es nicht abbricht.

`in_ready = !pending || out_ready` enthält einen kombinatorischen Pfad vom Ausgangspartner über den Eingang `out_ready` zum Ausgang `in_ready`. Der Sender darf `in_valid` nicht kombinatorisch aus `in_ready` bilden; der Empfänger darf in diesem Profil `out_ready` nicht kombinatorisch aus `in_valid` oder `in_ready` bilden. Das vermeidet die vereinbarten Schleifen im Zusammenschluss. Die äußeren minimalen und maximalen Ein- und Ausgangszeiten sind im Profil bewusst `null`: Ohne echte Partner, Bezugstakte und externe Verzögerungen kann hier kein I/O-Timing abgeschlossen werden. Die Taktperiode allein reicht für den Ready-Pfad nicht aus.

Die Annahme synchroner Partner gilt nicht automatisch für einen mechanischen Taster, einen externen Oszillator oder andere Taktdomänen. Ein reales Design benötigt gegebenenfalls Entprellung, geeignete CDC-Verfahren und einen spezifischen Reset- und Freigabevertrag; eine einzelne Synchronisationsstufe ist kein allgemeiner CDC-Nachweis. Elektrische Eignung, Spannungsversorgung, Pin-Bank und die relevanten Zeitbedingungen müssen anhand des tatsächlichen Geräts und der Platine nachgewiesen werden.

## Geplanter Funktionstest

Die Pseudotests setzen geeignete, zum tatsächlichen Profil passende synchrone Stimulus- und Beobachtungsmittel voraus. Der Testplan ist eine Erwartung, kein ausgeführtes Ergebnis:

1. Reset über eine aktive Flanke halten: Danach `out_valid=0`; während der Resetflanke zählt kein Transfer.
2. Nach Reset `0x12` anbieten und annehmen lassen. Bei Rückstau `out_ready=0` bleibt das gültige Ergebnis `0xED` stabil; nach Freigabe soll es genau einmal übernommen werden. Das erste Ergebnis kann frühestens an einer späteren Flanke als der Eingangsannahme übernommen werden.
3. Reset bei wartendem Ergebnis und bereitem Empfänger: Die Resetflanke zählt keinen Transfer, danach ist der Puffer leer; der geplante Partnervertrag behandelt den Vorgang als Abbruch.

Eine echte Prüfung muss ihre Beobachtungsphasen, konkreten Stimuli, Zeitvorgaben, Versionen, Messergebnisse und ihren Zielaufbau dokumentieren. Sie ersetzt auch dann nicht automatisch die statische Timingprüfung oder den Nachweis der elektrischen Kompatibilität.

## Hostcheck und gezielte Fehler

Voraussetzung ist Python 3.9 oder neuer. Vom Buchprojekt aus:

```sh
python3 beispiele/fpga/pruefung.py
python3 beispiele/fpga/pruefung.py --inject-fault duplicate-pin
python3 beispiele/fpga/pruefung.py --inject-fault missing-port
python3 beispiele/fpga/pruefung.py --inject-fault wrong-direction
```

| Fall | Unabhängig erwartete Diagnose | Exitcode |
| --- | --- | --- |
| Profil unverändert | `PASS: EX-019 fictional profile inventory matches; host check only` | 0 |
| `duplicate-pin` | Doppelbelegung von `PIN_IN_DATA_0`; außerdem falscher symbolischer Pin von `in_data[1]` | 1 |
| `missing-port` | `missing signal: out_ready` | 1 |
| `wrong-direction` | `direction mismatch: in_ready` | 1 |

Die Fehlervarianten verändern das geladene Profil ausschließlich im Arbeitsspeicher. Der Hostcheck vergleicht Metadaten und die vollständige, separat festgelegte Portliste, erkennt doppelte Signale und Pins und prüft Richtungen und symbolische Namen. Er erkennt nicht alle möglichen Fehler und führt keine Constraint- oder Pinprüfung eines Herstellers aus. Sein Bestehen belegt weder eine unterstützte Bankkonfiguration noch Timing, Synthese, Programmierung oder Boardfunktion.
