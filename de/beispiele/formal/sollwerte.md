# EX-014: Endlicher Modellvergleich und beschränkte Suche

`vergleich.pseudo` beschreibt einen sprachneutralen Prüfplan. `pruefung.py` enumeriert zwei getrennte, gewöhnliche Python-Modelle eines sehr kleinen binären Puffers. Weder das Listing noch ein C#-HDL-Entwurf oder ein Formalwerkzeug wird ausgeführt. Die Aufzählung ist vollständig **für das hier ausdrücklich definierte endliche Hostmodell und die jeweils genannte Eingrenzung**, nicht für das reale Produkt oder ein allgemeines HDL-Modell.

## Modell, Zustandsrelation und Vergleichsgrenze

Die Abstraktion von LP-01 hat ein statt acht Datenbits; eine akzeptierte Eingabe wird weiterhin komplementiert. Ein Zustand ist `(pending, data)` mit je einem Bit. `pending=0` macht den Ausgangsdatenwert ungültig; intern bleibt `data` erhalten, bis eine Eingabe angenommen wird. Die Eingabe `(reset, in_valid, in_data, out_ready)` besteht aus vier binären Bits. Reset wirkt synchron, hat Vorrang, leert `pending` und unterdrückt Ein- und Ausgangstransfers. Ohne Reset gilt `in_ready = !pending || out_ready`; ein Eingangstransfer benötigt `in_valid && in_ready`, ein Ausgangstransfer `pending && out_ready`. Bei gleichzeitigem Transfer wird der alte Ausgang übergeben und das neue komplementierte Eingangswort gespeichert.

Beide Modelle starten bei der Prüfung eines Einzelschritts mit **identischen internen Zustandsbits**. Verglichen werden `in_ready`, `out_valid`, der nur bei gültigem Ausgang betrachtete Ausgangswert, Eingangsannahme, übertragenes Ausgangsbit sowie der vollständige nächste Zustand einschließlich des ungültigen gespeicherten Datenbits. Der Zustandsvergleich ist stärker als reiner Vergleich gültiger Ein-/Ausgaben und verwendet eine konkrete Identitätsrelation. Allgemeine Äquivalenz verschieden kodierter oder anders initialisierter Implementierungen lässt sich daraus nicht folgern; dafür ist eine passende Zustandsrelation und Beobachtungsgrenze festzulegen.

Die Referenz formuliert die Übergänge als Transaktionswarteschlange, der Kandidat als Registerupdate. Die Muster und Ergebnisse wurden aus den Regeln getrennt angegeben; eine Übereinstimmung der beiden Implementierungen allein schützt dennoch nicht vor einem gemeinsam missverstandenen Vertrag. An jeder Flanke gilt das jeweilige Eingabetupel als stabil. Vierwertlogik, X/Z, physische Zeiten, Resetfreigabe, echte Simulatorphasen und das acht Bit breite Zielsystem liegen außerhalb der Abstraktion.

## Vollständiger Einzelschrittvergleich

Die vier Zustände `(0,0)`, `(0,1)`, `(1,0)`, `(1,1)` und alle 16 binären Eingabetupel bilden `4 × 16 = 64` Fälle. Für den unveränderten Kandidaten liefert die tatsächliche Hostenumeration **0 Unterschiede**. Unter exakt dieser Identitätsrelation, demselben Anfangszustand und den definierten binären Eingaben kann aus der gleichen Ausgangsbeobachtung und gleichem Nachfolgezustand induktiv Übereinstimmung für beliebig lange endliche Folgen dieses kleinen deterministischen Modells abgeleitet werden. Dies ist eine Aussage über die hier geprüften Python-Übergangsfunktionen, keine Eigenschaft einer anderen Umsetzung.

Die Mutation speichert bei vollem blockiertem Puffer und gültiger Eingabe fälschlich das komplementierte Eingabebit, obwohl keine Eingabe angenommen wird. Genau **2 der 64** Übergänge unterscheiden sich. Das erste nach der Enumerationsordnung gefundene Gegenbeispiel lautet:

| Vorzustand `(pending,data)` | Eingabe `(reset,in_valid,in_data,out_ready)` | Soll-Nachzustand | Mutierter Nachzustand |
| --- | --- | --- | --- |
| `(1,0)` | `(0,1,0,0)` | `(1,0)` | `(1,1)` |

Hier ist `in_ready=0`, die Eingabe wird also nicht angenommen. Das vorher gültige `0` muss unverändert bleiben; die Mutation schreibt das Komplement der angebotenen `0`, nämlich `1`. Der Unterschied betrifft zunächst den gespeicherten Nachzustand; das vor der Flanke gültige Ausgangsbit ist in beiden Modellen noch `0`.

## Beschränkte Suche ab leerem Start

Für diese zweite Prüfung wird der abstrakte Anfang `(0,0)` ausdrücklich gesetzt, keine physische Einschaltgarantie angenommen. Die Suche enumeriert alle 16 Eingabetupel unabhängig an jeder Flanke und vergleicht Beobachtungen und Nachzustände entlang jedes Präfixes. Sie zählt Zustände der **Referenz** einschließlich des Anfangs. In der Tiefe 1 entstehen 16 Präfixe und 3 erreichbare Zustände; in Tiefe 2 kommen 256 weitere Präfixe hinzu, zusammen 272 und 4 erreichbare Zustände. Die hier gezählte Suche bis Tiefe 2 ist keine globale Aussage über längere Folgen oder eine andere Ausgangsmenge. Die Eingabeenumeration enthält keine zusätzliche Prüfung allgemeiner Senderprotokolle über beliebig lange Folgen; der nachfolgende kurze Zeuge verletzt die Halteannahme nicht.

Für die Stallmutation gibt es bis Tiefe 1 **kein** abweichendes Präfix. Bei Tiefe 2 finden sich **vier** abweichende Präfixe. Der erste nach der festen Eingabereihenfolge gefundene kürzeste Zeuge ist:

| Flanke | Referenz- und Kandidatenzustand vorher | `(reset,in_valid,in_data,out_ready)` | Referenz danach | Mutation danach |
| ---: | --- | --- | --- | --- |
| 0 | `(0,0)` | `(0,1,0,0)` | `(1,1)` | `(1,1)` |
| 1 | `(1,1)` | `(0,1,1,0)` | `(1,1)` | `(1,0)` |

An Flanke 0 wird das Wort `0` angenommen und sein Komplement `1` gespeichert. Danach darf der Sender ein neues Wort `1` anbieten. An Flanke 1 ist der Puffer voll und blockiert; dieses Wort wird nicht angenommen und müsste bis zur späteren Annahme oder einem koordinierten Reset gehalten werden. Die Spur endet an dieser Stelle. Die Mutation ändert den gespeicherten Wert trotz Stall. Ein fehlerfreies Ergebnis bis Tiefe 1 ist daher kein Beleg, dass die Mutation fehlerfrei ist.

## Ausführung und Ergebnisstatus

Voraussetzung: Python 3.9 oder neuer. Aus dem Buchprojekt:

```sh
python3 beispiele/formal/pruefung.py
python3 beispiele/formal/pruefung.py --inject-fault stall
python3 beispiele/formal/pruefung.py --bounded-only --inject-fault stall --depth 1
python3 beispiele/formal/pruefung.py --bounded-only --inject-fault stall --depth 2
```

Der erste Aufruf meldet 0 Unterschiede bei 64 vollständigen Einzelschritten sowie 0 abweichende Präfixe bei Tiefe 2 und beendet sich mit Exitcode 0. Der zweite meldet 2 abweichende Schritte und 4 abweichende Präfixe, zeigt jeweils ein Gegenbeispiel und endet mit Exitcode 1. Der dritte meldet für die absichtlich fehlerhafte Variante bei Tiefe 1 kein Gegenbeispiel und endet mit Exitcode 0 für dieses **begrenzte Suchergebnis**; der vierte findet bei Tiefe 2 den Zeugen und endet mit Exitcode 1. Ein erfolgreicher begrenzter Lauf ist ausdrücklich kein allgemeiner Fehlerfreiheitsnachweis.

Ein später eingesetztes Formalwerkzeug könnte beispielsweise `bewiesen`, `widerlegt` oder `unbekannt` melden; deren Bedeutung hängt vom Werkzeug, den Annahmen und dem abgeschlossenen Prüfverfahren ab. `Unbekannt` ist hier nur ein mögliches Ergebnis eines anderen Werkzeugs: Dieses Beispiel simuliert keinen solchen Solverstatus und etikettiert weder einen Timeout noch ein fehlendes Ergebnis als `unbekannt` oder als Beweis. Ein tatsächlicher Nachweis für C# HDL benötigt eine konkrete Implementierung und ein dokumentiertes Sprach-, Modell-, Werkzeug- und Beobachtungsprofil sowie die dort ausgeführten Ergebnisse.
