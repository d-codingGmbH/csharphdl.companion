# LP-01: RTL-Basis und unabhängige Hostprüfung

Die Datei `basis.pseudo` ist eine sprachneutrale, nicht ausführbare RTL-Skizze für den Architekturvertrag E0 in `konzept.md`. Sie legt keine C#-HDL-Syntax, Operatorbreite, Beobachtungsphase oder Synthesefähigkeit fest. Die getrennte Datei `pruefung.py` implementiert ein gewöhnliches Python-Hostmodell; sie führt den Pseudocode nicht aus und ist keine HDL-Simulation oder physische Prüfung.

Die Vereinbarung gilt für acht Bit breite binäre Daten, eine gemeinsame steigende Flanke und synchronen Reset. `pending` ist die Gültigkeit des einen Eintrags. Beide Transfers beziehen sich auf Werte **vor** der Flanke und werden bei Reset unterdrückt. Bei leerem Eintrag gibt es kein kombinatorisches Durchreichen. Wird der alte Ausgabewert angenommen und gleichzeitig eine neue Eingabe angenommen, wird der alte Wert übertragen und der invertierte neue Wert danach gültig gespeichert. Während eines Stalls bleiben das gültige Ausgabewort und `pending` erhalten. Reset leert die Gültigkeit, hält das Datenregister und erfordert einen mit der Umgebung abgestimmten Abbruchvertrag. Vor dem ersten wirksamen Reset ist kein Einschaltzustand garantiert.

Der Hostcheck vergleicht unabhängig modellierte Operationen einer Eintragswarteschlange mit einem getrennten Übergangsmodell. Für jede Kombination von `pending`, Reset, `in_valid`, `out_ready` und beiden acht Bit breiten Datenwörtern werden Vorflankenausgaben, Transferereignisse und nächste Zustände verglichen: insgesamt 1.048.576 binäre Einzelschritte. Die zusätzliche sechsstufige Sollspur ist explizit vorgegeben und umfasst Reset bei belegtem Puffer, Annahme im leeren Puffer, zwei Stallflanken, gleichzeitigen Ein-/Ausgang und Ausgabe des zweiten Worts. Die Erwartung ist `ED` gefolgt von `CB`, abgeleitet aus `12 XOR FF` und `34 XOR FF`.

Aus diesem Verzeichnis mit Python 3 ausführen:

```sh
python3 pruefung.py
python3 pruefung.py --inject-fault
```

Der erste Aufruf soll `PASS: 1048576 binary transitions and 6 trace edges; host model only` ausgeben und mit Exitcode 0 enden. Der zweite aktiviert gezielt ein fehlerhaftes Überschreiben während des Stalls: Bei altem Ausgang `ED` und nicht angenommenem Eingang `34` setzt die Mutation fälschlich `CB`; der Vergleich meldet `FAIL` und endet mit Exitcode 1. Ein beliebiges anderes Argument wird von der Argumentprüfung abgelehnt.

Die vollständige Einzelschrittprüfung betrifft ausschließlich die beiden Hostmodelle und den angegebenen binären Wertebereich. Sie beweist weder, dass der Pseudocode oder eine spätere Umsetzung ausgeführt wurde, noch X/Z-Verhalten, Simulatorzeit, physische Timingbedingungen, Resetfreigabe, CDC/RDC, Zielabbildung oder eine erfolgreiche FPGA-Ausführung. Spätere C#-HDL-Tests benötigen die freigegebene API, ein festgelegtes Zeit- und Beobachtungsprofil sowie dokumentierte reale Ergebnisse.
