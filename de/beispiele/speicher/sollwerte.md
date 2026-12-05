# EX-028: Synchroner RAM, ROM und Kollisionsvertrag

EX-028 enthält bewusst kleine digitale Python-Hostmodelle und eine **nicht ausführbare Pseudocode-Skizze**, kein C#-HDL-Listing. Die Modelle legen einen möglichen Vertrag für Unterrichtszwecke fest; sie beschreiben keine konkrete Speicherprimitive und beweisen weder eine Syntheseabbildung noch das Verhalten eines Herstellers. Die erwarteten Ausgänge und Speicherzustände sind in der Tabelle unabhängig von der Modellfunktion als Sollwerte festgelegt.

## RAM-Modell

Der Speicher besitzt vier Wörter zu je acht Bit, einen Lese- und einen Schreibport und einen gemeinsamen Takt. Ein Schreibvorgang ersetzt das vollständige Byte; es gibt keine Byte-Masken. Vor der ersten Flanke enthält der Speicher hexadezimal `[12, 34, 56, 78]`, das Ausgangsregister ist `00`. Initialwerte sind hier eine Modellvorgabe, keine Annahme über die Einschaltwerte realer Hardware.

An jeder aktiven Flanke werden Enable, Adresse und Schreibdaten abgetastet. Der registrierte Leseausgang ändert sich gemäß Vertrag **nach** dieser Flanke. Ein anderes synchrones Register, das an derselben Flanke den Leseausgang abtastet, sieht dessen vorherigen Wert; eine nachgeschaltete Stufe muss deshalb in einer Latenzbetrachtung mitgezählt werden. Eine deaktivierte Leseoperation hält den Ausgang, auch wenn gleichzeitig geschrieben wird. Bei gleichzeitigem Lesen und Schreiben derselben Adresse liefert `read-first` den alten Speicherwert, `write-first` den neuen Schreibwert und `no-change` den vorherigen Ausgang. Bei verschiedenen Adressen liest das Modell den alten Wert der Leseadresse und schreibt die andere Adresse. Diese Kollisionsmodi sind ausdrücklich Modellauswahl; tatsächliche Ports und Garantien eines konkreten Zielbausteins müssen separat geprüft werden.

Aktivierte Lese- und Schreibadressen müssen in `0..3` liegen, aktive Schreibdaten in `0..255`. Eine ungültige aktivierte Adresse oder ein ungültiger Schreibwert weist den **gesamten** Modellschritt mit `ValueError` zurück, bevor Ausgang oder Speicher verändert werden. Eine deaktivierte Portadresse wird nicht ausgewertet. Diese Diagnose ist eine Modellkonvention, keine implizite Eigenschaft eines physischen Speichers.

### Von Hand bestimmte Sollspur

Alle Zahlen der Tabelle sind hexadezimal. Jeder Modus startet separat mit den Anfangswerten. `R` bedeutet aktiviertes Lesen, `W` aktiviertes Schreiben; die angegebenen Werte sind nach der jeweiligen Flanke.

| Schritt | Aktion | Ausgang read-first | Ausgang write-first | Ausgang no-change | Speicher danach |
| --- | --- | --- | --- | --- | --- |
| 1 | R0 | 12 | 12 | 12 | 12, 34, 56, 78 |
| 2 | R1 und W1=A5 | 34 | A5 | 12 | 12, A5, 56, 78 |
| 3 | R1 | A5 | A5 | A5 | 12, A5, 56, 78 |
| 4 | R0 und W2=9B | 12 | 12 | 12 | 12, A5, 9B, 78 |
| 5 | Lesen aus und W3=E1 | 12 | 12 | 12 | 12, A5, 9B, E1 |
| 6 | R3 | E1 | E1 | E1 | 12, A5, 9B, E1 |

Anschließend werden ungültige aktivierte Lese- und Schreibadressen `4` jeweils auch bei aktiviertem anderem Port abgelehnt; Ausgang und Speicher bleiben bei beiden Versuchen unverändert. Das Modell prüft den gesamten gespeicherten Zustand nach jedem Tabellenschritt, nicht nur den Ausgang.

## ROM-Modell

Der feste Inhalt ist `[C3, 5A, 00, FF]`, der registrierte Ausgang startet bei `00`. R2 ergibt `00`, R3 ergibt `FF`; ein deaktivierter Leseport hält `FF` selbst bei Adresse 4. Aktiviertes Lesen von Adresse 4 wird mit `ValueError` zurückgewiesen und lässt den Ausgang unverändert. Die Lesezeit folgt demselben registrierten Flankenvertrag wie beim RAM. Ein Schreibport ist nicht vorhanden.

## Aufrufe und Aussagegrenze

Benötigt wird Python 3 mit Standardbibliothek. Im Buchverzeichnis:

```sh
python3 beispiele/speicher/pruefe.py
python3 beispiele/speicher/pruefe.py --defekt read-first
```

Der Normallauf prüft die Tabellenwerte, den gesamten RAM-Inhalt und die ungültigen Adressen und endet mit `PASS: EX-028 RAM and ROM contracts match; host models only`, Exitcode 0. Der Mutationslauf verändert im Speicher-Modell den `read-first`-Fall so, dass bei Kollision der neue statt des alten Wertes ausgegeben wird. Schritt 2 meldet `FAIL: RAM read-first collision 1`; der Lauf endet mit Exitcode 1. Unbekannte Argumente beendet die Argumentprüfung mit Exitcode 2.

Rechnerisch enthalten sowohl RAM als auch ROM jeweils $4 \times 8 = 32$ Nutzdatenbits. Diese Zahl ist weder eine Ressourcenbelegung noch eine Aussage über Register, Block-RAM, Makros, elektrische Verzögerung oder Fläche. Für einen Vergleich möglicher Implementierungen wären unter anderem das echte Ziel, die vereinbarte Port- und Kollisionssemantik, Initialisierung, Werkzeugversion, Constraints und gemessene oder berichtete Ergebnisse erforderlich. Der Hosttest führt weder Synthese noch Timing- oder Hardwaremessung aus.

## Fiktiver Ressourcen- und Zeitvergleich

Der folgende Vergleich gibt ausschließlich **frei gewählte Modellzahlen** wieder. Für einen möglichen registerbasierten RAM mit den oben beschriebenen vier mal acht Bits zählen wir 32 Datenregisterbits und für den registrierten Leseausgang acht weitere Registerbits, zusammen 40. Decoder, Schreibfreigaben, Multiplexer, Takt- und Resetnetz und Verdrahtungsaufwand sind in dieser Elementarzählung nicht enthalten. Ob sich die konkrete Zieltechnologie so abbilden lässt und welche Fläche sie benötigt, ist damit nicht festgestellt. Das Festwert-ROM kann anders implementiert werden; die RAM-Zählung wird nicht auf dieses übertragen.

Für zwei hypothetische Register-zu-Register-Pfade verwenden wir jeweils ein vereinfachtes Zeitbudget von 3,0 ns und dieselbe Bedeutung der drei Summanden: Takt-zu-Ausgangszeit des Startregisters, kombinierte Datenpfadverzögerung und Setup-Zeit des Endregisters. Idealisiert sind Taktversatz und Unsicherheit hier null; weitere Anforderungen und Pfade sind nicht berücksichtigt. Die Zahlen sind frei gewählt, keine Messung und kein Bibliotheks- oder STA-Bericht.

| Betrachteter Pfad | Angenommene Summanden | Gesamt | Budget minus Gesamt |
| --- | --- | --- | --- |
| Kombinatorischer Lesepfad | 2,0 + 1,5 + 0,5 ns | 4,0 ns | −1,0 ns |
| Ein Teilpfad nach zusätzlicher Registeraufteilung | 1,0 + 1,0 + 0,5 ns | 2,5 ns | +0,5 ns |

Der zweite Wert betrifft **nur diesen einen Teilpfad**. Die weiteren Pfade der aufgeteilten Architektur, einschließlich ihres anderen Teilpfads, müssen separat analysiert werden; positiver Slack dieses Teilpfads belegt kein geschlossenes Gesamttiming. Die zusätzliche Registerstufe erhöht die Latenz und verändert den Zyklusvertrag. Die Zahlen begründen keine allgemeine Aussage, welche Speicherarchitektur schneller oder kleiner ist.

Der Normallauf prüft diese Rechnungen in ganzzahligen Pikosekunden gegen separat angegebene Sollwerte: `(4000, -1000)` und `(2500, 500)` für `(Gesamt, Slack)`. Der zusätzliche Fehlerfall

```sh
python3 beispiele/speicher/pruefe.py --defekt timing
```

setzt im Speicher des Prüfprozesses die angenommene Datenpfadverzögerung des zweiten Pfads auf 1,8 ns; das ergibt `(3300, -300)` ps und weicht vom Soll ab. Der Lauf meldet `FAIL: illustrative registered partial path total and slack in ps` und endet mit Exitcode 1. Auch dieser Fehlerfall ist nur eine Rechenprüfung.
