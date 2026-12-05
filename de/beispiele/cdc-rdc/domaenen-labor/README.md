# EX-027 · Die Domänengrenze lesen

Ein Einbit-Pegel wird im Quelltakt registriert und über zwei Register im Zieltakt weitergegeben. [boundary.tcl](boundary.tcl) ordnet acht Ports und zwei Taktgruppen einem begrenzten logischen CDC/RDC-Austausch zu. Lesen Sie die Daten als Beschreibung der Modulgrenze.

Starten Sie in diesem Ordner `python3 check.py`. [check.py](check.py) liest die drei verwendeten Befehlsformen als Daten und vergleicht Richtungen, Signalarten, Takte, Resetziele und Synchronisierungsattribute mit einer unabhängigen Porttabelle. Danach setzt der Test jeweils eine falsche Ausgangsdomäne, entfernt ein Resetziel und deklariert den synchronisierten Ausgang als kombinatorisch. Alle drei Varianten müssen am betroffenen Port scheitern.

Im Buch erfasst die erste Zielstufe den Pegel bei 50 ns und die zweite bei 64 ns. Eine physische Zuverlässigkeitsanalyse benötigt zusätzlich die Implementierung und Zellkennwerte.
