# Datenpfade und Systemtakt

Für die Handrechnung genügt Python ab 3.10. Starten Sie in diesem Ordner `python3 check.py`. Der Prüfer liest die Eingaben und Sollwerte direkt aus den drei Dateien `cases.json`. Er rechnet auch die Zeitpläne und den Vergleich der Systemtakte nach. Dieser Weg benötigt keine Entwicklungsumgebung und simuliert keine Hardware.

| Kapitel | Versuch | Worauf Sie achten sollten |
| --- | --- | --- |
| 1.24 | [Fields](Fields/Hardware.cs) | Liegt der Beginn des Paares bei 3, ist das einzelne Bit noch lesbar. Das Paar hat keinen gültigen zweiten Platz. |
| 1.38 | [schedule](check.py) | Ändern Sie die Zahl der Speichertakte und verfolgen Sie Ausführung und Rückschreiben. |
| 1.43 | [Reset](Reset/Hardware.cs) | Vergleichen Sie Busy und Antwort bei einer Löschung zwischen den Flanken und beim folgenden Schreiben. |
| 1.54 | [Bytes](Bytes/Hardware.cs) | Zeichnen Sie bei Maske 0101 nur die ersetzten Bytes neu. |
| 2.37 | [check_system](check.py) | Rechnen Sie 60 Takte zuerst mit dem Systemgrenzwert, dann mit 50 MHz. |
| 2.45 | [check_system](check.py) | Deuten Sie das Vierbitmuster 1000 einmal als vorzeichenlos und einmal als vorzeichenbehaftet. |

Für die native Simulation benötigen Sie das .NET SDK gemäß der Datei global.json der Ausgabe und die Community-Pakete 1.2.0. Öffnen Sie einen der drei Projektordner und starten Sie `dotnet run`. Die Projekte werden getrennt von der allgemeinen Projektmappe wiederhergestellt. Der gemeinsame [Prüfer](Program.cs) vergleicht jeden Ausgang nach dem Einschwingen mit der zugehörigen Zeile. Zeile 0 gibt den Anfangszustand vor. Zwischen zwei weiteren Zeilen liegen jeweils 10 ns. Bei einer Abweichung werden Zeile, Signal, Erwartung und Istwert ausgegeben.

Beginnen Sie mit den Originaldateien. Ändern Sie anschließend in einer Kopie einen Sollwert. Beide Prüfwege sollen den Fehler erkennen. Stellen Sie den Wert vor dem nächsten Versuch wieder her.
