# Nächste lokale Qualifikation: relevante Variation und reaktive Spielabdeckung

Entwurf vom 15. Oktober 2026; nicht reserviert, eingefroren oder ausführbar
freigegeben. Keine neuen Frames, Modelle, Authzugriffe oder Policies wurden für
diesen Entwurf ausgeführt. Grundlage ist die explizite Foundation
`1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc`; Rootreview/Exporterstand `f9fd7c8`
bleibt davon getrennte Koordination. Es gibt keine automatische O17/O18-Adoption.

Die Frage ist zuerst, **welche öffentlich unterschiedlichen Spielsituationen
unter identischen Aktionen eine sinnvolle Prüfung beobachtungsabhängiger
Steuerung erlauben**.
Eine Seedkennung, ein PRNG-Aufruf, dekorative Variation oder unterschiedliche
Gesamtreturns reichen dafür nicht. Erst danach folgt ein vorhandener Controller
gegen ein vorab eingefrorenes Replay. Es werden weder Learnerkomponenten noch
Methodenleistung, Rankings oder unabhängige Trainingsreplikationen gemessen.

## Ausgangsevidenz und Auswahl

Gelesen wurden Spielmatrix/STUDY_DESIGN sowie O07/O24/O27 im Entwicklungsplan und
die archivierten Diagnosen auf Root `87371be`. Kangaroo ist unter den beiden
bereits erklärten Aktionsfolgen in allen 12 Fällen gleich, tatsächlich 16.764
Frames. Das NOOP-/Bewegungsschema wird nicht wiederholt; zwei Schutzseeds bleiben
unbenutzt. Der endliche Befund erlaubt keinen globalen Determinismus-/Cachebeweis.

Seaquest `analysis-reviewed.json` auf `87371be` umfasst alle vier Fälle der Quelle
40786df, 104.870 Frames. Die öffentlichen Trajektorien unterscheiden sich zwischen
Seeds erstmals bei Entscheidung 103 unter vorher gleichen Aktionen. Die beiden
Reparaturreaktionen bei 85 betreffen dieselbe frühe Haikonfiguration; sie sind
keine zwei unabhängigen Bedrohungssituationen. Returns zeigen widersprüchliche
Paarrichtungen, erste Fenster keinen Lebensverlustvorteil. Dies ist ein positiver
endlicher Variationsbefund der alten Seaquest-Reparaturfamilie, kein Beleg der
Foundation-Laufzeit. Es werden dafür jetzt keine neuen Seaquestframes angefordert.

| Spiel | Frage/Entscheidung | Neues natives Maximum jetzt |
|---|---|---:|
| King Kong | Priorität: nichtdekorative Bombenvariation unter eingefrorenen identischen Aktionen im vorgesehenen Kernspiel qualifizieren |24.576|
| Pong | Danach: kurze reaktive Kontrollfrage mit absichtlich verschiedenen öffentlichen Paddelstarts; keine Suche nach vermeintlich wirksamen Seeds |14.976|
| Seaquest | Bereits positiver endlicher Altvertrag; zuerst0-Frame-Quell-/Inputbrücke bestimmen, kein automatischer Familienport |0|
| Donkey Kong | Deterministische Reproduktions-/Learnerfrage möglich; jetzt kein zusätzlicher Variationsnutzen begründet |0|
| Ms.Pac-Man/Frostbite | Spätere Erweiterung für Gedächtnis bzw. zyklische Geometrie nur nach einer konkreten offenen Frage |0|
| Kangaroo | Bestehenden endlichen Befund erhalten; Wiederholung desselben Schemas hat keinen neuen Erkenntniswert |0|
| Asterix | Kein passender Adapter/Decoder/Sensor/Manualvertrag; zunächst kein zusätzlicher Erkenntnisgewinn gegenüber Pong begründet |0|
| Montezuma | Andere Bewertungs-/Mechanikfrage; kein zusätzlicher lokaler Run aus dieser Auswahlentscheidung |0|

Das anfängliche Maximum beträgt **39.552 native Diagnoseframes**, nicht
Lernframes und nicht Finals. Beide Spiele brauchen getrennte neue Rootverträge
und Ledgerreservierungen. Root kann nur King Kong zuerst freigeben; aus dem
Ergebnis folgt keine automatische Pongausführung oder Budgetübertragung.

## King Kong:24.576 Frames, sechs vorab bestimmte Fälle

Vorab ausgewählt wird die **chronologisch erste** A3.2-Replikation
`jaxatari-kingkong-a32-sol61-xhigh-20261006-01`, ursprüngliche Quelle5bf7f669,
Policy-SHA256 `cea5150c7bb9d703e93fd4ef379796464296ba913a516b63063e30c163c612be`.
Die Auswahl richtet sich nicht nach dem besten Replikationsergebnis. Die Policy
bleibt unverändert. Read-only-Bytevergleich bestätigt: Runtime, Projektion,
KingKongSensor, PolicyProcess und PolicyWorker der Foundation sind exakt gleich
zu dieser ursprünglichen A3.2-Quelle; ihre Hashes stehen im JSON-Entwurf. Dies
ist Quellenkompatibilität, keine neue erfolgreiche Runtimeausführung.

Root weist drei **neue Explorationseeds R/A/B** nach Prüfung von Mainledger,
Registry, Nebenbranches und erhaltenen Quellen zu. Keine bestehende geschützte
Seedkennung wird benutzt. Falls der Diagnosebroker geschützte Folds voraussetzt,
werden zwei zusätzliche, ausdrücklich unbenutzte Guardseeds reserviert; sie
liefern keine Validierungsbeobachtung und kosten0 Frames.

Jeder Fall hat höchstens 1.024 Entscheidungen / 4.096 native Frames, repeat 4,
sticky 0, keine Startupaktionen und eine neue Runtime-/Policyinstanz. Reihenfolge:

1. Originalpolicy auf R; Aktionen dauerhaft einfrieren, bevor A/B geöffnet werden.
2. Dieselbe Policy auf R, neuer Worker/reset; Aktions- und Publictrace-Reproduktion.
3. Eingefrorenes Replay auf R; Reproduktionskontrolle der Aktions-/Runtimegrenze.
4. Dasselbe Replay auf A.
5. Dasselbe Replay auf A erneut; gleiche-Seed-Reproduktion unter festen Aktionen.
6. Dasselbe Replay auf B.

Die Referenzfolge wird niemals nach einem A/B-Befund verbessert oder ersetzt.
Nach frühem Referenzende gilt fest NOOP-Padding. Seedvariation wird nur im
vergleichbaren Präfix mit gleichen ausgeführten Aktionen behauptet; ein
unterschiedlicher Endzeitpunkt ist selbst ein Befund. Enden werden nicht durch
Reset oder neue Episoden aufgefüllt. Vorzeitiges Game-over spart Frames, erhöht
die Fallzahl nicht und begründet keine automatische Verlängerung.

Der 4.096-Framehorizont begrenzt den ersten Test auf frühe Bombeninteraktion; die
vorhandene Policy soll dazu ihre normale beobachtungsabhängige Route benutzen.
Native Quelle zeigt seedabhängige Bombenrichtung/-art und Princesszufall; diese
Quellenbeobachtung begründet die Frage, ersetzt aber nicht ihre Messung.
Nicht erreichte Bombenphasen bleiben ausdrücklich eine unzureichende Exposition.

Messungen: canonicalisierte öffentliche Beobachtungssets/Reward/Endklasse je
Entscheidung, erste vollständige öffentliche Abweichung, gesondert erste
Bomb/MagicBomb-Box-/Typabweichung, Spieler-/Hazardgeometrie und öffentliche
Score-/Lebens-/Endänderungen. Seed, Historyhandle und Transportzeit sind keine
Spielmerkmale. Princess-only-Unterschiede werden als solche berichtet und
qualifizieren keine Bombenrobustheit.

Der O08-Gate ist positiv nur bei reproduzierbarem R und A, einer unter gleichen
Aktionen belegten Bomben-/MagicBombvariation im tatsächlich erreichten
Spielerinteraktionsbereich und einer öffentlichen Beobachtungsfolge nach dieser
Abweichung. Als vorab bestimmter Näherungsbereich gilt Boxabstand horizontal ≤40
und vertikal ≤24 Pixel; dies ist eine Expositionsdiagnose, kein Kollisionsbeweis.
Nur fernes/dekoratives Flackern, zu kurze Episoden oder keine Variation bedeutet
„für diese Frage in diesem Horizont nicht qualifiziert“. Ein Wiederholungsfehler
stoppt weitere Fälle als technische Unklarheit; fehlende Fälle bleiben sichtbar.

Ein anschließender Policy-versus-Replay-Vergleich ist **ein neuer Rootentscheid**:
zusätzlich höchstens 8.192 native Frames für Originalpolicy auf den bereits als
Diagnosestarts deklarierten A/B, gekoppelt an die eingefrorenen Replayfälle.
Diese absichtliche Wiederverwendung muss separat im Ledger stehen; A/B werden
dadurch keine unberührten Finals. Sie wird jetzt weder reserviert noch als
Teil der 39.552 Frames angenommen. Die vorhandene Replay-CLI verlangt bereits
qualifizierte Variation und kann nicht unverändert die obige Sequenz ersetzen.

## Pong:14.976 Frames für eine andere, ausdrücklich kontrollierte Frage

Pong ergänzt reaktive visuelle Regelung mit kleinem Zustandsraum, nicht einen
weiteren langen Journalvergleich. Die Frage lautet: Kann ein vorab festgelegter
minimaler Ballverfolger unterschiedliche **sichtbare Paddelstarts** ausregeln,
während ein Referenzreplay dieselben Aktionen unabhängig von der Lage abspielt?
Der Entwicklercontroller ist kein gelernter oder unabhängiger Agent.

Runtime, Pongprojektion, SCHEMA und Manual sind auf `1d7cc0a` vorhanden. Der
Exporter schließt Pong noch aus; EXPERIMENT.json trägt alte 4.0.0-/Foldnamen und
keinen aktuellen Modell-/Ressourcenvertrag. Daher ist Pong noch **nicht als
Foundationexport startbar**. Vor Frames braucht es eine enge eigene Diagnose-
revision ab1d7cc0a, passenden Export-/Foldvertrag und geprüfte öffentliche
Aktions-/Sensorsemantik. Kein Port anderer Familien oder historischer Policies.

Die Nativequelle setzt dieselben physischen Resetwerte und schreibt den Key fort;
daraus folgt zunächst nur eine deterministische Arbeitshypothese. Eine weitere
Mehrseedserie würde hier das Kangaroo-Schema wiederholen. Stattdessen entstehen
drei **vorab erklärte** Startvarianten aus demselben frisch reservierten
Basisseed, je 16 öffentliche Entscheidungen: NOOP, RIGHT, LEFT. Das sind jeweils
64 voll verrechnete native Prefixframes. Gleiche verstrichene Zeit und gleicher
Seed dienen der Paarung; eine unbeabsichtigte Ball-/Rewardabweichung im Prefix
bleibt sichtbar. Geprüft werden am Aktivierungszeitpunkt gleiche öffentliche
Ball-/Opponentgeometrie und Scores bei verschiedenen Playerboxen. Scheitert das,
wird kein isolierter Paddelstartvergleich behauptet und der Controllerteil
gestoppt. Die Prefixe können auch Paddelträgheit erzeugen; gemessen wird die
Anpassung an öffentlich erzeugte Starts, kein reiner kausaler Y-Positionseffekt.
Es wird keine natürliche Seedvariation behauptet.

Vor der Controllerdiagnose werden aus jeweils neuem Reset sechs 8-Entscheidungs-
Proben ausgeführt: NOOP, RIGHT, LEFT, UP, RIGHTFIRE, LEFTFIRE. Kosten ≤192 Frames.
Geprüft werden Player-/Ball-/Opponentboxen, Richtung/Clipping, die dokumentierten
Paddelbewegungen und Reward-/Endbuchhaltung; UP muss entsprechend der Quellhypothese
der NOOP-Paddelbewegung entsprechen. RIGHTFIRE/LEFTFIRE sind nur bezüglich der
Paddelbewegung Aliases: FIRE kann laut Quelle einen späteren Ballkontakt boosten.
Die kurze Probe belegt deshalb keine globale Aktionsäquivalenz. Eine Abweichung stoppt den Controllerteil und
wird nicht durch geänderte Probe oder Manualkorrektur innerhalb des Runs geheilt.

Der neue minimale Controller wird vor Frames als Quelle eingefroren: aus
öffentlichen Player-/Ballboxzentren bei Player.cy>Ball.cy+4 RIGHT, bei
Player.cy<Ball.cy−4 LEFT, sonst NOOP. Fehlt Player oder Ball, gilt NOOP; mehrere
nicht eindeutig zuordenbare Objekte derselben Rolle sind ein technischer Fehler.
Reset setzt nur eigene Erinnerung zurück.
FIRE-/Serveannahmen aus dem ausdrücklich hypothetischen Manual sind zuvor gegen
die tatsächliche Native-/Aktionssemantik zu prüfen; nötige Änderungen verlangen
einen neuen Sourcefreeze vor dem ersten Frame.

Jeder Hauptfall beginnt mit seinem 64-Frameprefix, dann Workerreset und höchstens
512 Entscheidungen/2.048 Diagnoseframes. Sieben Fälle kosten ≤14.784 Frames:
Referenzcontroller auf NOOP-Start, dessen eingefrorenes Replay auf NOOP-Start,
Controller und Replay auf RIGHT-Start, Controller und Replay auf LEFT-Start,
abschließend dasselbe NOOP-Replay als Reproduktionskontrolle. Innerhalb der
RIGHT-Paarung zuerst Replay, innerhalb LEFT zuerst Controller. Der Referenzreplay
wird vor beiden Varianten persistiert, nach frühem Referenzende gilt NOOP-Padding.

Prefixreturns/-kosten werden separat erhalten; diagnostischer bounded return
beginnt erst bei Aktivierung und verwendet denselben 2.048-Framehorizont. Prefixe
werden dadurch nicht kostenlos. Der Runtimeguard umfasst ausdrücklich 528
Entscheidungen/2.112 Frames ab Reset; der Aktivierungspunkt setzt nur den
diagnostischen Bodyzähler und die eigene Workerhistorie zurück. Kein Reset oder
Nativezustandseingriff am Aktivierungspunkt. Ein natürliches Ende im Prefix ist
ein fehlgeschlagener Start mit erhaltenen Kosten, kein gültiger Bodyreturn.
Gemessen werden tatsächliche unterschiedliche
Paddelstarts, Aktionsabhängigkeit, erste gemeinsame/abweichende öffentliche
Zustände, Ballannäherungen/Paddle-Kontakte als öffentliche geometrische Indikatoren,
Punktdifferenz, Endklassen und vollständige Kosten. Kein automatischer Restart,
keine verborgene Nativezustandsmanipulation. Fehlt eine relevante Ballannäherung,
ist dieser Horizont für Leistung uninformativ; keine spontane Verlängerung.

Pong kann so als reaktiver Mechanismusgegenfall qualifiziert werden. Die gezielt
hergestellten Startvarianten sind weder zufällige unberührte Starts noch
unabhängige Learner; zwei bessere Returns wären kein allgemeiner Robustheits-
oder Methodenbeweis. Eine spätere Lernstudie wäre ein gesondertes Ziel.

## Vor jedem echten Frame noch zu schließen

Die vorhandenen Instrumente auf Research6b6f2f3 sind vorhanden: exakte
Capsuleprüfung/Seedtraceclient, Replaygenerator/-collector und tatsächlich lokal
qualifizierter PolicyProcess-Pythonweg. Der Rootdriver auf `87371be` ist hart auf
Kangaroo/two-sequence/five-seed zugeschnitten; er kann diesen Entwurf nicht
unverändert reservieren/ausführen. Es gibt keinen bereits qualifizierten leeren
Mehrspielrunner für die obigen Phasen. Nötig ist ein enger neuer Rootclient mit
festem Fallplan und persistentem Before/After-/Aktions-/Budgetjournal, kein
allgemeines Framework und keine Policyoptimierung.

Vor Rootreservierung: exakte Quellen/Runner/Policy-/Worker-/Pythonbytes, sechs
sanitisierte Capsuledateien oder ausdrücklich deklarierter policy-only Public-
Inputweg, Native/Assets/Runtime/Ladeabhängigkeiten, Rohdaten/-Traceformat,
Frame-/Zeitgrenzen und Ergebnisvertrag einfrieren. Der Pythonpin aus der
qualifizierten Workerbasis ist 3.12.14/SHA30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e;
sein tatsächlicher aktueller Bytezustand und die neuen Programme brauchen ihre
lokale 0-Frame-Qualifikation. Beide Arme verwenden denselben Sandboxworker.
Das ist Koordinatorcode über öffentliche Beobachtungen; keine unabhängige
Discovery-Kapsel und keine Behauptung privilegierter Controllerisolation.

Je Fall 120s operative Sicherungsgrenze, pro Serie 600s; sie sind Censorgrenzen,
kein primäres Budget. Sie werden vorab anhand Rootpreflight bestätigt. Fehler,
unsichere Reservierungen, unpublizierte Antworten, ausgefallene Fälle und
Cleanup-/Reportingfehler bleiben erhalten. Keine Ersatzseeds, Wiederholung nach
Fehler, implizite Erweiterung, Cachegleichsetzung oder Pooling über Verträge.
Natürliche Enden und volle Horizonte verwenden unverändertes bounded-return-v1;
operative Präfixe sind kein vollständiger Return. Diese Diagnose hat typisierte
Fall-IDs einschließlich absichtlich wiederholter Seeds; sie wird nicht als
`scored_panel` mit eindeutigen unabhängigen Seedstarts ausgegeben. Pong-Bodyreturn
ist ein ausdrücklich eigener Abschnittsestimand mit Activation-Snapshot,
Rewarddifferenz und vollständiger Bodybuchhaltung, kein rückwirkender
Foundation-Finalscore. Die endklassenbezogene Eligibilityregel bleibt erhalten;
für diese mehrfach gepaarten Mechanismusfälle gibt es keinen Panelprimärmittelwert.
Zukünftige geschützte Panels
und die bestehenden Kangaroo-Schutzseeds bleiben unangetastet.
