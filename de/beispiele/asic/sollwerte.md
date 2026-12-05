# EX-020: Die Konsistenz eines fiktiven Übergabeplans prüfen

`uebergabe.json` ist ein erfundenes, maschinenlesbares Inventar für eine mögliche ASIC-Übergabe der Messwertstation LP-01, **kein** fertig geliefertes Übergabepaket. Die `uebergabecheckliste.md` beschreibt, welche Sachverhalte je Rolle später festzulegen wären. `pruefung.py` ist ein getrennter Hostvalidator der hier festgelegten Planstruktur und kein EDA- oder Sign-off-Werkzeug.

Die fachliche Sollkonfiguration lautet: LP-01, acht Datenbits, eine gemeinsame steigende Taktflanke, synchroner aktiv hoher Reset und der kombinatorische Pfad `out_ready` nach `in_ready`. Der Reset bricht wartende Transaktionen gemäß Partnervertrag ab und zählt auf seiner Flanke keinen Transfer. Die 100 MHz sind eine fiktive Lehrannahme. PDK, Bibliotheken und externe minimale/maximale I/O-Zeiten sind nicht festgelegt (`null`).

Das Inventar muss genau je einen Eintrag der Rollen `rtl-export`, `interface-contract`, `timing-constraints`, `technology-profile`, `verification-plan` und `report-index` enthalten. Für dieses Lehrbeispiel sind alle als `planned` mit `artifact: null` gekennzeichnet. Der Validator vergleicht Konfiguration und Schnittstellenvertrag mit unabhängigen Sollangaben und miteinander, prüft die Rollen auf Vollständigkeit und Duplikate und verweigert eine andere Lieferbehauptung. Er prüft ausdrücklich keine Existenz realer Lieferdateien und keinen tatsächlichen Bericht; bei einem späteren echten Paket wäre diese Prüfung gesondert zu implementieren und durchzuführen.

Voraussetzung ist Python 3.9 oder neuer. Vom Buchprojekt aus:

```sh
python3 beispiele/asic/pruefung.py
python3 beispiele/asic/pruefung.py --inject-fault missing-artifact
python3 beispiele/asic/pruefung.py --inject-fault contract-mismatch
python3 beispiele/asic/pruefung.py --inject-fault false-delivery
```

| Fall | Unabhängig erwartete Diagnose | Exitcode |
| --- | --- | --- |
| Plan unverändert | `PASS: EX-020 fictional handoff plan is consistent; host check only` | 0 |
| `missing-artifact` | Inventarrolleneintrag `rtl-export` fehlt | 1 |
| `contract-mismatch` | Schnittstellenbreite 16 widerspricht Soll und Konfigurationsbreite 8 | 1 |
| `false-delivery` | Für `rtl-export` wird der hier nicht gedeckte Status `delivered` behauptet | 1 |

Die Fehler werden ausschließlich im Arbeitsspeicher eingebracht; keine Datei wird verändert. Der erste Fehler betrifft das Fehlen eines **Inventareintrags**, nicht den Nachweis einer fehlenden echten Datei. Der Check erfasst nicht jede mögliche Unstimmigkeit. Sein Bestehen bedeutet weder Synthese oder Timingabschluss noch physisches Sign-off oder Fertigungsfreigabe.
