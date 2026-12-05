# EX-047 · Fester Startabstand und Reset

[Scheduled.cs](Scheduled.cs) nimmt in jedem zweiten Takt ein Fünfbit-Paar an. Zwei Flanken später steht entweder die Summe oder das verdoppelte XOR am Ausgang. Der Ausgang nimmt jedes gültige Wort ab. Der feste Zeitplan ergänzt die Pipeline mit Rückstau aus dem Hauptbeispiel.

Folgen Sie der [Installationsanleitung](../../../README.md) bis einschließlich `dotnet build`. Öffnen Sie in diesem Ordner ein Terminal und führen Sie `python3 check.py` aus. Bei Bedarf wählt `--dotnet` einen anderen Pfad zum .NET-SDK aus.

[check.py](check.py) führt die Schaltung nativ aus. Zwei von Hand aufgestellte Flankentabellen prüfen Ready und den alten Ausgang vor der Flanke sowie den neuen Ausgang danach. Im zweiten Lauf sperrt Reset die Annahme eines Worts und verwirft ein ausstehendes Ergebnis. Nach zwei Freigabeflanken verschiebt sich der erste offene Platz. Erwartet werden 140 geprüfte Werte. Die anschließende Gegenprobe kompiliert eine Variante, die den Selektor um ein Register zu früh liest. Bei 125 ns meldet sie 11 statt 22. Die Tabellen prüfen konkrete Folgen. Die statische Prüfung aller zugelassenen Startzustände wird im Buch erläutert.
