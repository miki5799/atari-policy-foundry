# Entwicklungsbericht 011 — Replayvergleich, Vergleichsvertrag, Pong und Pi

Stand: 16. Oktober 2026. **23 von 27 Zielen sind im erklärten Umfang erfüllt;
vier bleiben offen.** Neu abgenommen sind O08, der begrenzte Vergleich einer
beobachtungsabhängigen Policy mit festem Aktionsreplay, O03, der konkrete
Vergleichsvertrag, O24, die ausgewählte Spielvorbereitung, und O15 als technischer
Foundation-Pi-Adapter. Echte neue
Modellantworten, Authimporte und unabhängige Learner bleiben entsprechend der
Nutzerentscheidung zurückgestellt. Das Gesamtziel bleibt aktiv.

Dieser Bericht erfasst genau einen neuen KingKong-Lauf mit 8.192 Spielframes,
die anschließende reine Rohdatenauswertung, Pong-Quell-/Sensorprüfungen, die
lokalen Vertragsprüfungen und vier getrennte Pi-Qualifikationsversuche.
Die Pi-Zustandszähler beziehen sich auf Toy-Einheiten und erhöhen die Zahl der
Spielframes nicht. Es gibt keine neuen Finalpanels oder unabhängigen Lernruns.

## O08: Die bestehende Policy schlägt das feste Replay in beiden erklärten Fällen

Die ursprüngliche Rep1-Policy wurde vorab festgelegt und genau einmal auf den
bereits diagnostizierten Entwicklungsstarts A/B ausgeführt. Vergleichswerte
sind die vorab festgelegten chronologischen Replayfälle 3 und 5 des früheren
Laufs. Keine Phase wurde nach ihrem Ergebnis ausgewählt. Beide Seiten haben
je Fall denselben Horizont von 4.096 Frames und 1.024 Entscheidungen.

| Entwicklungsstart | Originalpolicy | Festes Replay | Differenz | Erste unterschiedliche Aktion |
| --- | ---: | ---: | ---: | ---: |
| A, 100001799 | 450 | 0 | +450 | 338 |
| B, 100001800 | 350 | 50 | +300 | 354 |

Die Aktionsindizes beginnen bei null. Bis zur Eingabe der ersten abweichenden
Aktion stimmen die öffentlichen Beobachtungen überein. Die erste spätere
Beobachtungsabweichung liegt bei 340 beziehungsweise 356. Zusammen mit der
vorher belegten relevanten Startvariation beantwortet dies die vereinbarte
begrenzte Robustheitsfrage. Die Ergebnisse isolieren weder den Beitrag einer
bestimmten Bombenreaktion noch einen allgemeinen Vorteil der Lernmethode.
Es sind wiederverwendete Entwicklungsstarts, keine frischen Finals.

Root-, Host-, Client-, Journal- und unabhängige SQL-Auswertung stimmen überein:
8.192 Frames abgerechnet, beobachtet und abgeschlossen, null Unsicherheit,
2.048 abgeschlossene und checkpointed Reservierungen, 2.050 öffentliche
Historyzeilen und 2.054 fertige Receipts. Beide Fälle enden am Horizont.
Die ursprünglichen geschützten Starts 100001801/100001802 wurden nicht benutzt.
Der äußere Lauf dauerte rund 58,33 Sekunden; acht beobachtete Prozesslebensläufe
und die leere bekannte Prozessgruppe sind erhaltene endliche Lifecyclebelege.

Vor dem Lauf waren Quelle, Daten, Runtime, Evaluator und getrennte Rootauthority
gebunden; der kanonische Reservierungscommit ist `4276740`. Der neue Adapter
`e0301d1` bleibt vom ursprünglichen `8758595`/`5eef312`-Loadingnachweis getrennt.
Die Originalbelege werden nicht nachträglich zu einer umfassenderen OS-Garantie.
Zwanzig Laufartefakte sind erneut gehasht, darunter vier verlustfrei komprimierte
Rohdateien mit ursprünglichen und gespeicherten Hashes.

Der unabhängige Analyzer hatte zwei vermeidbare Fehler: zunächst fehlte der
gebundene Kompressionsdecoder, danach wurde `op` statt `method` zur
Methodenzuordnung verwendet. Beide Originalfehler bleiben erhalten. Die sieben
erfolgreichen Erststufen und die später korrigierte SQL-/Reconciliationstufe
sind durch Hashes verbunden; ein neuer gemeinsamer Gesamtdurchlauf wird nicht
behauptet. Kein Spiellauf wurde dafür wiederholt.

Nach der unabhängigen Auswertung wurden ausschließlich drei veraltete
Reservierungsfelder im aktuellen Registryeintrag angeglichen. Ihre alten Werte
bleiben ausdrücklich als Allocation-Snapshot erhalten. Der historische
Terminalbeleg bindet weiterhin `ed06…`; die spätere Metadaten-CAS hat den
eigenen Beleg `02e24012…` und Registryzustand `0c4ebb36…`. Kosten, Seeds, andere
Runs und Originalreceipts bleiben unverändert; 148 Einträge und
`next_seed=100001806` bleiben bestehen.

## O03: Ein ausführbarer Vergleichsvertrag mit ehrlicher Ausführungsgrenze

Die neue deaktivierte Studie `kingkong-journal-pilot-v2` bindet dieselben
22 Ressourcen-, Storage-, Telemetrie- und Scoringbedingungen in beiden Armen.
Der tatsächliche Studienconfigadapter wählt GPT-6.1-Sol mit `xhigh`; der
abweichende historische Spieldefault wird separat dokumentiert. Die einzige
gezielte öffentliche Dateiänderung ist die angehängte Journalinstruktion in
`RUN.md`. Werkzeuge, Sensoren, Aktionen, automatische Kontextprojektion,
Kandidatenauswahl und Stoppregeln bleiben für beide Arme gleich.

Geplant sind drei unabhängige Learner je Arm in drei seriellen Paarblöcken,
100.000 Lernframes und 7.200 Sekunden Sicherheitsfrist je Learner. Das ergibt
höchstens 600.000 Lernframes. Vier Finale mit je 200.000 Frames pro Learner sind
separat mit höchstens 4,8 Mio. Frames ausgewiesen. Die Nutzerobergrenze für
einen später gesondert vereinbarten Lernrun bleibt 1 Mio. Frames je Learner.
Es gibt keine automatische Verlängerung, Wiederholung oder Wiederaufnahme.

Alle sechs geplanten Learnerslots bleiben im Nenner, einschließlich fehlender
Runs. Der primäre Paarmittelwert fehlt, solange nicht alle drei Paare vollständig
vorliegen. Unvollständige Episodenprefixe und alte `mean`-Felder werden nicht
zu einem vollständigen Score. Gültiges vollständiges Gameplay bleibt bei einem
zusätzlichen Reporting- oder Cleanupfehler auswertbar; dessen technischer Fehler
wird getrennt erhalten. Finale innerhalb eines Learners zählen nicht als
unabhängige Learner. Journalnutzung wird nach dem Freeze geprüft; Nichtbefolgung
führt nicht zum nachträglichen Ausschluss aus dem zugewiesenen Arm.

Die tatsächliche Freezeauswahl ist präzisiert: vorhandene `policy.py`, kein
Fallback auf eine ältere gültige Datei; die bestehende Zulassung über mindestens
einen verbrauchten Validation-A/B-Fold und den bekannten Prozessstop bleibt
erhalten. Fehlende Finalzulassung wird als fehlendes Ergebnis berichtet.
Die kontrollierte Wiederaufnahme O17 ist ein optionaler separater Faktor.

Sieben lokale Prüfungen auf `7c9f4f7` bestehen: tatsächliche deaktivierte
Armausgaben samt Modellwahl, vollständige sechs Slots, fehlender ganzer Learner,
unvollständiger 9.000-Punkte-Prefix, gültiger 300-Punkte-Return trotz Reportingfehler,
Doppelerfassung und vollständig unzugeteilte Slots. Zuvor scheiterten zwei
Vorbereitungen an einer veralteten Inventargröße und einer unvollständigen
deklarierten Storage-Quellenliste. Beide bleiben getrennt erhalten. Der Review
fand zusätzlich den Modelldefault und die unpräzise Kandidatenbeschreibung vor
dem erfolgreichen Versuch. Es wurde keine Runtime geändert.

O03 erfüllt damit das ursprüngliche Ziel der konkreten Vergleichsmatrix und
testbaren Runbedingungen. Die tatsächlichen privaten Panelstarts, Lauf-IDs,
aktuelle Python-/Loadingidentität und kanonische Reservierung werden erst vor
einer später erlaubten Ausführung festgelegt. Die produktive Providerroute und
verdeckte Samplingdefaults sind nicht empirisch verifiziert; O20 bleibt offen.
Die Vorschauen enthalten keinen ausführbaren Startconfig. O01/O02 werden durch
synthetische Auswertungsdaten nicht erfüllt.

## O24: Pong ist für die ausgewählte Erweiterungsfrage vorbereitet

Die durch O27 ausgewählte Erweiterung ist Pong als reaktive Ergänzung zu
KingKong. Der neue Quell-/Sensor- und Diagnosevertrag `4ce8a11` mit Evidenz
`9771b64` ist unabhängig auf `080c362` geprüft. Aktionen, Manual und sechs
öffentliche Dateien sind gebunden. Die Sensorprüfung verknüpft den ausgewählten
nativen Getter und Packcode auf Quellebene mit dem unveränderten reinen
Pythondecoder und gezielten synthetischen öffentlichen Zeilen.

Zehn gezielte Fälle bestehen. Sie decken unter anderem Sensorrollen, inaktive
Objekte, Geometrie-/HUD-Konventionen, Quellbufferbindung, Admission und
Kosten-/Fehlergrenzen ab. Der Review verifiziert elf kuratierte Dateien, sechs
ausgewählte Quelldateien und 36 unveränderte Kernquellen. Es wurden keine
JAX-/Getter-/Packberechnungen oder nativen Pong-Trajektorien ausgeführt.

Der auswählbare Diagnosevertrag begrenzt sechs Fälle mit je acht Entscheidungen
und Repeat vier auf höchstens 192 Frames, bindet die spätere tatsächliche
Runtime-/Rootinvokation und erhält Prefix, offene Wirkung und Primärfehler.
Dieser zusätzliche native Aufruf ist nicht erfolgt und für das ursprüngliche
Vorbereitungsziel keine pauschale Pflicht. Ein später beauftragter Lernlauf
braucht seine eigene Reservierung, vollständige Istkosten und korrekt berichtete
Finals. Die Vorbereitung ist kein neuer Pong-Leistungsscore.

## O15: Foundation-Pi ist im technischen Konformitätsumfang abgenommen

Die explizite Foundation-Pi-Anbindung `a4ff24c`/`fd486b4` bindet Backend,
Quellen, SDK/Node, Kontext, Ereignisse und ausgewählte Freezeintegration.
Der unabhängige Quellenreview `e009c81` findet keinen erforderlichen Fix an
dieser vorbereiteten Integration. Frühere v4.1.2-Belege bleiben getrennt.

Die erste tatsächliche lokale Qualifikation scheiterte an einem fehlenden leeren
`CODEX_HOME` vor Broker oder SDK. Der zweite Versuch belegt gleiche öffentliche
Brokerwirkungen des direkten Sandboxwegs und des echten installierten SDKs mit
Faux-Antworten: Übergänge, History, Budget und folgenlose Verweigerungen stimmen
überein. Opaque IDs und Restsekunden werden zur Gegenüberstellung normalisiert;
tatsächliche physische Receipt-/Datenbankgrößen bleiben separat erhalten und
innerhalb ihrer Grenzen. Eine Gleichheit dieser Speichergrößen wird nicht behauptet.

Der anschließende Runtimefehler zeigt eine falsche Fixtureerwartung. Seine vier
beobachteten Toy-Einheiten waren bereits mit dem Fehlerreply checkpointed:
12 Einheiten bleiben konservativ berechnet, vier sind abgeschlossen, null
unsicher, null in der öffentlichen History. Die erneute Abfrage derselben
Request-ID gibt denselben Fehlerreply ohne zweite Wirkung zurück. Die
ursprüngliche Runtimeexception, die danach falsche Budgetassertion und die
sekundären SDK-/Serienasserts bleiben getrennt erhalten.

Ein dritter, ausschließlich auf Abbruch begrenzter Versuch erreicht echten
SDK- und Toolabort. Danach scheitert eine weitere Fixtureannahme: zwei gestartete
SDK-Anfrageereignisse entsprechen nicht zwingend einem einzigen erreichten
Faux-Callback. Die nachfolgende Bestätigungsdatei fehlt, und das äußere Warten
endet im Timeout. Kernelstop und die fünf ausgewählten originalen
Supervisor-Freezeanweisungen sind damit noch nicht als erfolgreicher Fall belegt.
Der Versuch bleibt fehlgeschlagen. Keiner der beiden erfolgreichen Brokerarme
wurde wiederholt.

Der vierte Versuch auf `a86435e` führt ausschließlich den noch offenen
Abbruch-/Stop-/Freezeablauf aus. Er besteht mit einem tatsächlichen SDK und
einem Faux-Callback. Zwei SDK-Streamversuche besitzen jeweils eindeutige
korrelierte Start-/Endereignisse; der zweite wird vor dem Faux-Delegate
abgebrochen. SDKversuche, tatsächliche Faux-Callbacks und externe Requests sind
ausdrücklich getrennte Größen. Es gibt null externe Requests.

Die genaue beobachtete Toolidentität und ihr verbundener Pfad zum noch lebenden
Node werden vor dem Abort gespeichert. Nach dem wirklichen Toolabort stoppt die
unveränderte Prozessverwaltung den bekannten lebenden Nodebaum verifiziert;
die gespeicherte Toolidentität fehlt anschließend oder ist ein Zombie. Erst
danach laufen die fünf exakt ausgewählten ursprünglichen Supervisoranweisungen
für Dateizulässigkeit, Freezeverzeichnis und Policykopie. Die eingefrorenen Bytes
stimmen mit der synthetischen Eingabepolicy überein. Keine Finalzulassung wird
erteilt. Das ist ein enger tatsächlicher Abbruch-/Artefaktfall, kein vollständiger
Supervisor-/Finaldurchlauf oder Beweis über beliebige unbekannte Nachfahren.

Der Bericht enthält damit vier SDK-Sessions, sechs Faux-Callbacks und insgesamt
36 berechnete, 28 beobachtete/abgeschlossene, null unsichere sowie 24 öffentliche
Toy-Einheiten. Das sind null Spielframes und null Modellinferenz. Alle eigenen erfassten
Popenroots sind beendet; eine vollständige Host-/Prozessliniengarantie wird
daraus nicht abgeleitet. Der vierte Versuch fügt null Broker-/Toywirkungen hinzu.
Die früheren drei Versuche bleiben in ihrem ursprünglichen Fehlerstatus;
es wird kein gemeinsam erfolgreicher Gesamtdurchlauf behauptet.

O15 ist anhand der getrennten Foundation-Quellenintegration, unabhängigen
Quellenprüfung, tatsächlichen öffentlichen Brokerkonformität, konservativen
Fehler-/Receiptkosten und gezielten SDK-Abbruch-/Freezeprüfung angenommen.
Die synthetische Konformität beantwortet die technische Adapterfrage. Antwortqualität,
Lerneffizienz und Kontextunterschiede unter echten unabhängigen Modellen bleiben
gesonderte Forschungsfragen; daraus wird keine empirische Harnessüberlegenheit.

## Teamreview und nächste Arbeit

Infrastruktur hat den Runtime-/Analysefehler sauber getrennt und die SQL-Lücke
ohne weitere Spielframes geschlossen. Die zwei vermeidbaren Protokollannahmen
sind konstruktive Kritik: Kompression und öffentliche Methodenhülle müssen vor
der ersten Auswertung aus der gebundenen Quelle gelesen werden. Der anschließende
O03-Review war besonders wertvoll, weil er eine echte Modellabweichung und die
Kandidatenregel vor der erfolgreichen Prüfung aufdeckte.

Research hat einen deutlich konkreteren Vertrag samt Missingnessregeln und
wirklich deaktivierten Armausgaben geliefert. Die Inventar- und Closurefehler
zeigen, dass die gesamte gewählte Zusammensetzung vor dem ersten Export aus
Git abgeleitet werden muss. Die offengehaltenen Fehlversuche und die Trennung
von Planung, Runtimefreeze und tatsächlich unabhängiger Messung sind belastbar.

Operations hat den produktiven Backendpfad gezielt ergänzt und bereits reale
lokale SDK-/Brokerwirkungen gezeigt. Positiv sind die vollständigen Teilkosten
und der Verzicht auf Wiederholung erfolgreicher Fälle. Die zuletzt korrigierte
Fixture leitet ihre Ereignisprüfung aus der tatsächlichen SDK-Semantik ab:
Ein Requeststart ist kein Beleg für einen erreichten Faux- oder Provideraufruf.
Die ursprünglichen Fehler bleiben trotz nachfolgendem Timeout sichtbar; künftige
Fehler bei beendetem Node werden unmittelbar mit ihrer gespeicherten Ursache
übernommen. Die zwei falschen Fixtureannahmen bleiben konkrete Verbesserungspunkte.

| Offenes Ziel | Konkreter nächster Schritt |
| --- | --- |
| O01 | Nach späterer Freigabe alle vorgesehenen frischen Learner einschließlich Fehlläufen gemeinsam auswerten. |
| O02 | Journalintervention mit tatsächlicher Nutzungsprüfung und mehreren unabhängigen Learnern je Arm messen; keine Bündelung mit Harness-/Resumefaktoren. |
| O13 | Eine konkrete vorhandene erlernte Fähigkeit mit belegter Herkunft wiederverwenden oder kombinieren und Reichweite, Kosten und möglichen Nutzen kontrolliert prüfen; zunächst nur lesender lokaler Entwurf. |
| O20 | Produktiven Modellfolgekontext erst nach geänderter Nutzerfreigabe prüfen; derzeit keine Requests oder Authimporte. |

O01/O02/O20 bleiben aufgrund der Entscheidung für lokale Tests zurückgestellt.
O13 ist die nächste lokal bearbeitbare Aufgabe. Alle anderen
23 Ziele sind in `status.json` mit ihrem erklärten Scope und ihren Originalbelegen
erfasst. Der ursprüngliche Entwicklungsplan bleibt unverändert.
