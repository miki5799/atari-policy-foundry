# Begrenzte Bewegungsunsicherheit: lokaler Mechaniknachweis

Die neue Policy erfüllt den vor der Messung festgelegten geometrischen Vertrag
auf den ausgewählten öffentlichen Eingaben. Bei einem quantisierten Stillstand
nach einer Aufwärtsbewegung vermeidet sie den sofortigen Rückweg in das erklärte
Risikoband. Das ist ein nachgewiesener Unterschied der ausgeführten Controller
und ihrer modellierten Geometrie. Eine neue native Folgetrajektorie, weniger
Kollisionen, ein tatsächlicher Schusstreffer oder ein Leistungsgewinn wurden
nicht gemessen.

## Quellen und erhaltene Versuche

| Rolle | Pin | Ergebnis |
| --- | --- | --- |
| Unveränderte alte Reparaturbasis | `40786dfbf43ae2ceb391d3915a3658a60e769469` | Original/current, PolicyProcess und Worker bleiben byteidentisch. |
| Neue Policy und vorab erklärter Vertrag | `5dd6fa81727b027755ea84e9f5db4d912e6165a5` | Attempt01: erster Seatbelt-Workerstart scheiterte im äußeren Ausführungskontext vor erfolgreicher Konstruktion; Fehler und Cleanup bleiben erhalten. |
| Erweiterter Prüftreiber, gleiche Policy | `a6d3e916d020f7416dcb68ed9452262d7f847b42` | Attempt02: drei tatsächliche Seatbelt-Worker, sechs deklarierte Prüfgruppen bestanden. |
| Getrennt deklarierter aktivierter Stillstandssuffix | `50cba2a1a74011e29aa1d582820aa36584367d13` | Zwei tatsächliche Seatbelt-Worker; sichtbare Aktivierung und anschließendes Erlöschen bestanden. Keine Policyänderung. |

Die neue Policy hat an allen drei Pins SHA256
`6317c8bfa03640ab9b625dd91ab9cc77e8654ea8f2667438c00e5f2129fddbd3`.
Die Rohbelege sind unverändert nach `evidence/` kopiert. `AUDIT.json` und
`audit_evidence.py` prüfen unabhängig von Controller-/Runtimeausführung die
Gitquellen, Byteidentität, Herkunft der öffentlichen Präfixe und die primäre
Geometrie. `MANIFEST.json` bindet die kuratierten Dateien. Die eigenständige
Peerreview ist zum Zeitpunkt dieses Ergebnisstandes angefragt und ausstehend.

## Was sich konkret ändert

Ein eindeutiger, aufeinanderfolgender öffentlicher Shark-Versatz von -1, gefolgt
von einem beobachteten Versatz0, erzeugt genau eine Entscheidung mit Intervall
[-1,0]. Der beobachtete Versatz bleibt0. Ein zweites0 beendet die Unsicherheit;
ein neuer von0 verschiedener Versatz ersetzt sie sofort, auch beim Vorzeichen-
wechsel. Reset, Lebenswechsel, Beobachtungslücke, mehrdeutige Zuordnung,
unplausibler Sprung oder ein nicht zugeordnetes neues Objekt löschen sie.
Die bestehenden Zuordnungsschwellen bleiben unverändert.

Der Ein-Schritt-Bewegungskorridor enthält aktuelle Belegung und beide
Intervallendpunkte. Der bestehende Schussrisikoabschlag wird nur angewandt,
wenn die Feuerlinie bei der bestehenden begrenzten Treffzeit in allen
prognostizierten Boxen liegt. Dies verspricht keinen tatsächlichen Treffer.
Zielwahl, Sauerstoff-, Auftauch-, Horizontal- und übrige Aktionslogik bleiben
unverändert. Ein echter Stopp unmittelbar nach Bewegung erhält bewusst eine
zusätzliche konservative Entscheidung; das ist eine erklärte Nebenwirkung.

## Primärer Vorher-/Nachherfall

Beide historischen Präfixe enthalten alle öffentlichen Eingaben0..87.
Original und current reproduzieren jeweils ihre88 eigenen aufgezeichneten
Aktionen. Alle drei Controller erhalten anschließend beide Präfixe mit Reset.
Die neue Policy unterscheidet sich von current auf jedem Präfix ausschließlich
bei Eingabe86; es gibt keine früheren verschwiegenen Unterschiede. Gegenüber
Original unterscheiden sich die neue Policy und die frühere Reparatur bereits
bei85. Vollständige Aktionsfolgen stehen in `evidence/ATTEMPT_02.json`.

Auf der historischen current-Eingabe86 steht der Player bei y71,h11, der
Shark bei y96,h7. Die vorausgehende öffentliche Bewegung97→96→96 erklärt
Intervall[-1,0] und Korridor y95..103. Das alte strikte Risikoband ist gapy<10.

| Controller | Tatsächlich gewählte Aktion | Modellierter Player-y | Erklärter vertikaler Abstand |
| --- | --- | --- | --- |
| Original | DOWNFIRE13 | 75 | 9 |
| current40786df | DOWNFIRE13 | 75 | 9 |
| neue Policy | FIRE1 | 71 | 13 |

Damit erfüllt die neue Aktion das vorab geometrisch erklärte Ziel. Entscheidend
ist der Abstand zum Korridor, nicht lediglich eine andere Aktionsnummer. Die
erhaltene native Bewegung75→71→75→71 war zuvor beobachtet worden; beide alten
Begegnungsfenster hatten jedoch0 Lebensverluste. Eine schädliche Folge dieses
Rücksteuerns war damit nicht belegt.

Nach abweichender Aktion bleiben spätere Eingaben die historischen Daten.
Insbesondere enthält Eingabe87 weiterhin den alten Player-y75. Dieses
chronologische Teacherforcing ist kein nativer Rollout der neuen Policy und
liefert keine neue Folgezustands-, Kollisions- oder Überlebensevidenz.

## Regressionen und die Grenze des ersten Stillstandsfalls

Reine Geometrieprüfungen zeigen -1/0/-1, +1/0/+1, stationäre0/0/0,
-1/0/+1 sowie Erlöschen beim zweiten0. Lücke, Reset, Lebenswechsel,
Mehrdeutigkeit und großer Sprung löschen die Erweiterung. Im erklärten
Feuerlinienfall entfällt bei [-1,0] der alte Faktor0.45; beim stationären
Intervall[0,0] bleibt er erhalten. Das sind geometrische Voraussetzungen.

Die tatsächlichen Controllerfälle umfassen drei stationäre Höhen70/82/95,
Vorzeichenwechsel, Bewegung mit anschließendem Stopp, Lücke, Mehrdeutigkeit,
Lebenswechsel und expliziten Reset. Die erklärten Gleichheiten bestanden.
Der generische Bewegung-dann-Stopp-Fall war für sichtbare Aktivierung jedoch
zu schwach: alle Controller wählten durchgängig Aktion15. Er allein belegt
kein beobachtbares Ein- und Ausschalten im vollständigen Controller.

Deshalb wurde vor einer getrennten Messung `STOP_SUPPLEMENT.md` eingefroren.
Nach echtem Präfix0..85 erhalten current/new drei ausdrücklich synthetische
Kopien der öffentlichen Eingabe86 mit Schritten86/87/88. Objekte bleiben fest;
dies sind keine behaupteten nativen Nachfolger. Ergebnis:

| Suffix | Intervall | current: Aktion/y/Abstand | neu: Aktion/y/Abstand |
| --- | --- | --- | --- |
| Erstes0 | [-1,0] | 13 / 75 / 9 | 1 / 71 / 13 |
| Zweites0 | [0,0] | 13 / 75 / 10 | 13 / 75 / 10 |
| Drittes0 | [0,0] | 13 / 75 / 10 | 13 / 75 / 10 |

Die Erweiterung aktiviert sich im gewählten vollständigen Controller sichtbar
und endet beim zweiten0. Ein anhaltend stationärer Shark löst in diesem Fall
keine fortgesetzte zusätzliche Flucht aus. Die unveränderten Policybytes
wurden dafür nicht nachjustiert; die frühere schwache Probe bleibt erhalten.

## Kosten, Informationsgrenze und O14-Abschluss

Fünf Worker wurden in zwei erfolgreichen lokalen Prüfungen konstruiert und
aufgeräumt; ein früherer erster Startversuch scheiterte vor erfolgreicher
Konstruktion. Es gab0 neue native Spielframes, Modelle, Providerrequests,
Authinspektionen/-importe, echte Reservierungen und Finals. Der frühere native
Seaquestversuch bleibt eine eigene historische Messung mit eigenen Kosten.
Policy, Worker, expliziter Interpreter, öffentliche Daten und Prüftreiber sind
gepinnt. Es wurden keine privaten Simulatorzustände oder unabhängigen Learner
verwendet. Die neue Policy ist koordinierte Reparatur, keine neue Entdeckung.

O14 verlangt konkrete Situationen vor/nach der Änderung und relevante
Regressionen. Dieser Stand belegt genau die lokale mechanische Reaktion unter
festen öffentlichen Eingaben einschließlich Aktivierung, Reset und Erlöschen.
Der Plan verlangt keinen zusätzlichen Nachweis einer unabhängigen finalen
Überlegenheit, um einen lokalen Fix zu beschreiben. Für die stärkere Aussage,
dass die neue Policy die Verhaltensgrenze im tatsächlich laufenden Spiel
behebt, fehlt jedoch weiterhin ihre native Vorher-/Nachhertrajektorie. Diese
Grenze wird nicht durch Teacherforcing oder andere Aktionszahlen geschlossen.
Ein gegebenenfalls später ausgewählter kleiner nativer Fall müsste die
erklärte Korridorreaktion und passende Regressionen beobachten, mit eigenem
Freeze-/Reservierungsvertrag. Er ist hier weder durchgeführt noch autorisiert.
Unabhängige finale Leistung und Nutzen bleiben separat ungemessen.
