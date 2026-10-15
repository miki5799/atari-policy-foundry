# Unabhängige lokale O14-Mechanikreview

Der kuratierte Stand `2156b9219b52fea88434e1f3c8ab0491b26411b4` wird für den
erklärten endlichen Mechanikumfang akzeptiert. Es wurde keine erforderliche
Code- oder Ergebniskorrektur gefunden. Die Prüfung war lesend: Gitquellen,
Dateihashes, öffentliche Eingaben, vorhandene Workerresultate und Geometrie.
Keine Policy, Worker, SDK oder Spielruntime wurde erneut ausgeführt; hinzu
kamen keine Spielframes, Resets, Reservierungen, Modelle oder Authzugriffe.

Der O14-Plan verlangt konkrete Situationen vor und nach der Änderung sowie
relevante Regressionen und eine getrennte Darstellung von lokalem Fix und
unabhängiger finaler Leistung. Die beobachtete lokale Reaktion erfüllt diesen
Vorher-/Nachherumfang auf den ausdrücklich ausgewählten öffentlichen Eingaben.
Eine neue unabhängige Finalüberlegenheit ist dafür kein zusätzliches Plangate.
Die stärkere Aussage einer im laufenden Spiel behobenen Verhaltensgrenze bleibt
dagegen unbelegt: Es gibt keinen nativen Rollout dieser neuen Policy.

## Quell- und Belegbindung

Der ursprüngliche Vertrag und die neue Policy wurden mit `5dd6fa8` vor dem
ersten Workerstart committed. Der erhaltene erste Versuch scheiterte vor einer
erfolgreichen Konstruktion. `a6d3e91` trägt die tatsächliche Prüfung mit drei
Seatbelt-Workern. Der getrennte, vor seiner Messung committed aktivierte
Stop-Suffix `50cba2a` trägt zwei weitere Worker. Die Policybytes sind an allen
drei Pins identisch: SHA256
`6317c8bfa03640ab9b625dd91ab9cc77e8654ea8f2667438c00e5f2129fddbd3`.
Original/current, PolicyProcess und Policyworker bleiben zur Basis `40786df`
unverändert; ein Policy-/Runtimeport wurde durch diese Review nicht vorgenommen.

Auf dem sauberen Kurationpin wurden der Manifesthash
`7eb7c1ea28ba328653dd46410c39fd6bb347f02744ec3f751a63e0f9c636a2a1`
und alle 15 gebundenen Dateien lesend geprüft. Die drei kuratierten Resultate
sind bytegleich mit den erhaltenen Rohresultaten. Beide komprimierten Präfixe
sind exakt die chronologischen ersten 88 öffentlichen Eingaben ihrer gepinnten
vollständigen Traces. Driver- und Vertragshashes stimmen mit den jeweiligen
historischen Quellpins überein. Das wiederholt keine Workerqualifikation.

## Mechanik und Gegenfälle

Die Änderung hält nach einem eindeutig zugeordneten, aufeinanderfolgenden
nichtnulligen Shark-y-Versatz genau einen beobachteten Nullversatz als Intervall
einschließlich null vor. Der tatsächlich beobachtete Versatz bleibt null.
Der zweite Nullversatz beendet diese Erweiterung; ein neuer nichtnulliger
Versatz ersetzt sie sofort. Reset, Lebenswechsel, Beobachtungslücke, große
Sprünge oder fehlende beziehungsweise mehrdeutige Zuordnung verhindern das
Fortschreiben. Die Zuordnung bleibt eine begrenzte öffentliche Boxheuristik
ohne stabile Objektidentität oder versteckte Velocity.

Der Swept-Bereich enthält aktuelle Belegung und Intervallendpunkte. Die
Schussprojektion verwendet für den Risikoabschlag die Schnittmenge aller
vorhergesagten vertikalen Boxen; bei der erklärten positiven Treffzeit ist
`predicted_high <= fireline <= predicted_low + height` dafür geometrisch
konsistent. Die übrige Entscheidungslogik bleibt im Quellvergleich gleich.

Beide vollen Präfixe reproduzieren jeweils die 88 eigenen Original- bzw.
current-Aktionen. New und current unterscheiden sich auf jedem Präfix nur bei
Input 86. Auf dem current-Pfad ist ihre eingehende öffentliche Historie bis
einschließlich 85 gleich; die lokale Änderung wird dort nicht durch frühere
abweichende neue Aktionen erklärt. Der vorab erklärte Fall zeigt:

| Policy | Gewählte Aktion | Modelliertes Player-y | Abstand zu y95..103 |
| --- | --- | --- | --- |
| Original/current | DOWNFIRE 13 | 75 | 9 |
| Neu | FIRE 1 | 71 | 13 |

Damit vermeidet die neue Entscheidung das deklarierte strikte Risikoband
`gapy < 10`. Das ist ein modellierter Ein-Schritt-Abstand, kein gemessener
Folgezustand oder Kollisionsnachweis. Gegenüber Original beginnt die bereits
vorhandene current-Reparatur bei 85 abzuweichen; auch diese Grenze bleibt im
Resultat sichtbar.

Die stationären, Vorzeichen-, Lücken-, Mehrdeutigkeits-, Lebens- und Resetfälle
bleiben erhalten. Der erste generische Stopfall mit durchgängig Aktion 15 war
für sichtbare Aktivierung vakuos. Der neue getrennte Suffix behebt diese
Beleglücke ohne Policyänderung: current `[13,13,13]`, new `[1,13,13]` bei drei
festen öffentlichen Shark-/Player-Konfigurationen mit Schritten 86/87/88. Er
zeigt Aktivierung am ersten Nullversatz und gleiches Verhalten ab dem zweiten.
Eine tatsächliche stationäre Bedrohung kann bewusst eine zusätzliche
konservative Entscheidung erhalten; die endliche Expiry begrenzt diese
Nebenwirkung im erklärten Fall.

## Aussagegrenzen

Nach der ersten abweichenden Aktion bleiben alle weiteren Eingaben historische
oder ausdrücklich synthetische Daten. Der feste Player-y im Stop-Suffix ist
kein eigener nativer Nachfolger eines nach unten steuernden current-Controllers.
Die Review akzeptiert deshalb weder fortgesetzte sichere Flucht noch bessere
Kollisionen, Schusstreffer, Leben oder Gesamtscores als gemessen. Die zwei
erhaltenen frühen Seaquest-Situationen sind auch keine unabhängigen
Bedrohungsreplikationen. Neue native Vorher-/Nachhermessung, falls später
gewünscht, benötigt ihren eigenen Freeze- und Reservierungsvertrag.
