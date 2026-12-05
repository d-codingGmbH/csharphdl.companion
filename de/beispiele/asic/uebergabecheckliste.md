# EX-020: Checkliste einer geplanten ASIC-Übergabe

Diese Liste ist ein didaktischer Ausgangspunkt für einen abzustimmenden Übergabevertrag. Sie ist keine tatsächlich abgegebene ASIC-Übergabe. Das Manifest enthält Inventar und Annahmen, aber keine der unten beschriebenen technischen Lieferdateien. Verantwortlichkeiten, Format und Abnahmekriterien hängen vom realen Projekt und seinen Partnern ab.

## Inhalt und Schnittstellen

| Rolle im Manifest | Bei einer realen Übergabe vorab vereinbaren und prüfen |
| --- | --- |
| `rtl-export` | Freigegebener Quell- oder Exportstand, oberste Einheit, Dateiliste, Parameter, Abhängigkeiten, Versionen, bekannte Einschränkungen und benötigte Blackboxes. |
| `interface-contract` | Portnamen und -breiten, Richtung, Takte, Reset und Freigabe, Protokoll, Datenhaltung, Abbruch und Bereitschaftspfad. Änderungen gegenüber dem Referenzvertrag kenntlich machen. |
| `timing-constraints` | Takt- und Flankenbeziehungen, Ein-/Ausgangsannahmen einschließlich Minimum/Maximum, Unsicherheiten, Betriebsarten, begründete Ausnahmen und Zuständigkeit für offene Werte. |
| `technology-profile` | Vereinbarte Zieltechnologie, zulässige Bibliotheken und PDK-Versionen, unterstützte Ecken und Betriebsbedingungen, verfügbare Rechte sowie Bibliotheks- und Toolkompatibilität. |
| `verification-plan` | Anforderungen, Referenzmodell, Test- und Abdeckungsplan, Beobachtungsphasen, Rückstau und Reset, Äquivalenzstrategie, CDC/RDC und verbleibende Grenzen. |
| `report-index` | Zugeordnete Berichte und Prüfergebnisse mit Identität des Entwurfs und Auftrags, Versionen, Laufstatus, offenen Warnungen, Ausnahmen und Verantwortlichen. |

Diese sechs Rollen sind eine bewusst kleine Lehrstruktur, keine vollständige allgemeingültige ASIC-Lieferliste. Je nach Übergabephase können beispielsweise auch DFT-Vorgaben, Testmodi, physische Schnittstellen, Versorgungskonzept, physische Bibliotheken, Platzierungs-, Stromversorgungs- und Integritätsannahmen, Layoutdaten und Fertigungsunterlagen erforderlich sein. Welcher Partner welche Teile erstellt und welche Prüfungen erwartet, muss schriftlich festgelegt werden.

## Geplanter Abgleich

1. **Konfiguration:** LP-01, Breite 8 und Lehr-Takt 100 MHz sind Annahmen. Echtes Gerät beziehungsweise Technologieprofil, Bibliotheken, externe Zeiten und unterstützte Betriebsarten auswählen, bevor daraus ein Implementierungsauftrag abgeleitet wird.
2. **Vertrag:** Sender und Empfänger übernehmen die Ready-/Valid-Regeln, einschließlich synchronem Resetabbruch ohne Transferzählung. Der kombinatorische Pfad `out_ready` nach `in_ready` wird bei der Schnittstellen- und Timingplanung berücksichtigt; er darf nicht ohne Begründung ausgeschlossen werden.
3. **Prüfungen:** Funktion und Schnittstellen mit geeigneten Test- oder Formalmethoden gegen den vereinbarten Stand prüfen. Timingabdeckung, Ausnahmen, CDC/RDC, Reset, Technologie- und Bibliotheksannahmen sowie projektspezifische weitere Prüfungen gesondert bewerten.
4. **Übergabe:** Jedes benötigte reale Artefakt mit Rolle, Version, Herkunft, Integrität und zugehöriger Konfiguration identifizieren. Berichte dem geprüften Stand zuordnen; fehlende oder nicht bestandene Prüfungen offen ausweisen. Integritätswerte allein belegen weder Authentizität noch fachliche Richtigkeit.
5. **Annahme:** Abweichungen, offene Punkte, Ausnahmen, Zuständigkeiten und die vereinbarten Abnahmekriterien zwischen den Partnern dokumentieren. Ein Export, ein positiver Einzelbericht oder ein formal vollständiges Manifest ist kein physisches Sign-off.

Vorliegend sind alle sechs Einträge `planned`, ihre Artefakte `null`; weder Dateien noch Berichte noch Ergebnisse werden damit als geliefert oder ausgeführt behauptet. Es gibt keine konkrete Bibliothek, keinen PDK, keinen Synthese-, Timing- oder Sign-off-Lauf und keine Fertigungsfreigabe.
