# Entwicklungsbericht 010 — Dateiversiegelung und abgeschlossene Wiederaufnahme

Stand: 16. Oktober 2026. **19 von 27 Punkten sind im erklärten Umfang erfüllt;
acht bleiben offen.** O17 ist jetzt als kontrollierte Wiederaufnahme mit
konsistentem Learnerarbeitsbereich abgenommen. Dieser Bericht fügt null
Spielframes, Reservierungen, Learner-, CLI-, SDK- oder Modellaufrufe hinzu.
Die aktuelle Freigabe bleibt nur lokale Tests; unabhängige Modellstudien und
Providerdiagnosen sind weiterhin zurückgestellt. Die Lernobergrenze bleibt
1 Mio. Frames je Learner-Run.

## Was O17 jetzt konkret abdeckt

Die neue explizite Revision
`jaxatari-baseline-A3.2-foundation-controlled-learning.2` versiegelt beim
kontrollierten Stop den vollständigen Capsuleinhalt: Policy, Notizen, öffentliche
Dateien, Mailbox und lokale Pythonstarter. Run, Generation, ursprüngliche
Authority, kanonischer Arbeitsordner, Verzeichniseinträge, Dateitypen, Metadaten,
Größen und SHA256 gehören zusammen. Es gibt keine pauschalen Pfadausnahmen.
Symlinks und besondere Dateitypen sind in dieser Resumevariante nicht zulässig.

Der Seal entsteht erst nach dem verifizierten Stop der bekannten Prozesse.
Stopreceipt und Owner binden dasselbe private Manifest. Die Wiederaufnahme
prüft es unter dem vorhandenen Runlock vor Ownerwechsel und Brokerstart sowie
nach dem Restore unmittelbar vor dem Learnerstart. Danach wird erneut die
ursprüngliche absolute Frist geprüft. Veränderte, hinzugefügte, entfernte oder
anders gebundene Dateien verweigern die Wiederaufnahme. Es erfolgt keine
Rekonstruktion oder automatische Reparatur. Alte Stops ohne diesen Seal lassen
sich nicht still in die neue Revision migrieren.

Eine Verweigerung vor dem Ownerwechsel startet keine neue Generation, keinen
Broker und keinen Learner. Sie lässt den ursprünglichen Owner, Stop, Seal,
Session-, Fold-, Budget- und Telemetriebeleg erhalten; eine zusätzliche private
Terminalreceipt wird für diese Admissionverweigerung nicht geschrieben.
Scheitert dagegen die Erstellung des Seals nach dem Stop, entsteht best effort
ein terminaler Fehlerbeleg und ein fehlgeschlagener Ownerzustand. Ein zusätzlicher
Fehler beim Schreiben dieser Belege verdeckt den ursprünglichen Fehler nicht.

Quelle `792c2f5`, Produktionscode `63cea32`, Evidenz `703d4d2` und unabhängiger
Review `9285696` sind getrennt. Der Reviewer hat alle 16 Manifestdateien sowie
43 bestehende Quelldateien gegen vier Gitstände erneut gehasht. Die historischen
Basen `c0866fc`, `89d7ed5` und `7252985` sind für diese Dateien bytegleich;
39 bleiben in der neuen Revision unverändert. Die vier gezielten Integrationen
betreffen Coordinatorprüfungen, Quellenlisten, Telemetriekomposition und Export;
hinzu kommt der neue Dateisealhelper. Broker, Spielruntime, Zustandsserializer,
History, Budget, Folds, Sensoren, Scoring, Kontext/Session, Prozessverwaltung und
Policyworker bleiben unverändert.

## Prüfungen und begrenzte Aussage

Es wurden echte lokale Dateien, NOFOLLOW-Zugriffe relativ zu Verzeichnissen,
Streaminghashes, exklusive fsync-Manifeste, flock und Owner-CAS verwendet.
Broker, Prozessbesitz, Session/Telemetrie und Popen waren für diese neuen
Metadatentests ausdrücklich gemockt. Simulator- und Workerimporte wurden
verboten. Der tatsächliche deaktivierte Export erzeugt sechs öffentliche Dateien
und bindet den Helper in Resume-, Storage- und Telemetriequellen ein.

Der erste Versuch auf `d409be9` enthält neun bestandene Fälle und einen
Fixturefehler: Für den Post-Restore-Fall fehlte eine leere Ereignisdatei, sodass
der vorgesehene Prüfpunkt nicht erreicht wurde. Die Produktionsbytes blieben
unverändert. Nur die betroffene Testvoraussetzung und die gezielte Auswahl
wurden auf `792c2f5` korrigiert; der zweite Versuch führte ausschließlich diesen
Fall erfolgreich aus. Es wird kein gemeinsamer Zehnfachdurchlauf behauptet.
Beide ursprünglichen Logs und Qualifikationsmetadaten sind erhalten.

Die Fälle belegen unveränderte Wiederaufnahme des ganzen Dateiinventars,
Policy-/Notizänderungen, neue/gelöschte/versteckte Dateien, Mailbox-/PATH-Drift,
Modusänderungen, Alias-/FIFO-/Inventarlimitverweigerung, manipuliertes Manifest,
fehlenden Legacyseal, unveränderten Owner bei Pre-CAS-Drift und Ablehnung eines
veralteten sequenziellen CAS. Drift erst nach dem gemockten Restore verweigert
Popen; Broker-/Capturecleanup wird versucht, und der ursprüngliche Driftfehler
bleibt trotz eines zusätzlichen Capturefehlers erhalten. Die neue sequenzielle
CAS-Prüfung ersetzt keine historische echte Konkurrenzprüfung.

O17 wird anhand der zusammengehörenden Belegkette angenommen:

| Vertragsbestandteil | Beleg |
| --- | --- |
| Echte lokale CLI-/Session-/Budgetwiederaufnahme und unsichere Wirkung | Die zwei tatsächlichen CLI/Loopback/Toy-Fälle auf `c0866fc`, Bericht 007 |
| Wiederaufnahme eines echten Spielzustands nach verbuchter Wirkung vor Antwort | `7252985`/`e6af6f9`, einmalig 128 Seaquest-Frames, unabhängige Rohprüfung `c4e37a4`, Bericht 009 |
| Unbemerkte Änderung des veränderlichen Learnerarbeitsbereichs verhindern | Dateiseal `792c2f5`, getrennte 9+1 Metadatenfälle, Evidenz `703d4d2`, Peer `9285696` |
| Keine doppelte Fold-/Budgetnutzung und kein automatischer Finalübergang | Unveränderte Broker-/Durable-/Fold-/Sessionimplementierung mit den ursprünglichen Recoverybelegen und neuem Admissiongate |

Der Dateiseal ist eine endliche Driftprüfung im gestoppten Zustand. Er ist weder
ein Backup noch eine atomare Dateisystemaufnahme oder eine vollständige Host-
oder Speicherplatzgarantie. Inventargrenzen bestimmen die Resumezulässigkeit.
Nach einem zulässigen Start darf der Learner weiterarbeiten; ein späterer Stop
versiegelt seine neue Generation. Nicht fortsetzbare asynchrone Jobs bleiben
mit Identität, Prefix und Kosten terminal und werden nicht neu ausgeführt.
Eine universelle Prozessliniengarantie oder ein zusätzlicher pauschaler
CLI-plus-Spiel-Test wird nicht als neues ursprüngliches Abschlussziel eingeführt.
Es wird auch kein neuer tatsächlicher Lauf auf `792c2f5` behauptet.

## Weitere Arbeit und kritischer Review

Der O08-Zweifall-Rootadapter liegt auf `acd57d7` mit Evidenz `ba34e16` vor.
Sein Erfolgspfad verlangt jetzt übereinstimmende Ledger-, Host-, Client- und
Fallkosten, null offene Wirkung und null Unsicherheit. Zwei gültige und sieben
ungültige Metadatenfälle sind geprüft; natürlich verkürzte Fälle dürfen geringere
Istkosten haben. Der ursprüngliche nur lesbare Ledgerzugriff genügte hierfür
nicht. Dieser von Root benannte Fehler ist korrigiert.

Der unabhängige Operationsreview fand danach einen weiteren konkreten Fehler:
Ein Fehler beim Schreiben des Hostresultats kann den ursprünglichen Laufzeitfehler
ersetzen; ähnliche Ergebnis-/Terminalpfade müssen ihre Primärfehler erhalten.
Der enge Fehlerfix läuft auf einem separaten Branch. Deshalb bleibt der
höchstens 8.192 Frames große Vergleich unreserviert und ungestartet. Seine
Starts A/B sind ausdrücklich wiederverwendete, bereits diagnostizierte
Entwicklungsstarts; sie werden später nicht als frische Finals bezeichnet.

Pong hat eine getrennte Sourcekorrektur `9a8dbd2` mit Evidenz `5c72a4f`:
Jeder tatsächlich gelesene öffentliche Quellbuffer muss vor Templateersetzung
seinen bereits gebundenen Hash treffen. Ein Gegenfall zeigt, dass die alte
Version trotz gleicher Prüfidentitäten davor/danach zwischenzeitliche RUN-Bytes
exportieren konnte. Zwei gezielte Checks prüfen die sechs Austauschfälle und
den normalen Export. Der tatsächlich frühere Export `a295c79`/`b442144` wurde
von Root vollständig aus Gitbytes und deklarierten Platzhaltern rekonstruiert;
er wird nicht nachträglich umgeschrieben. Öffentliche Pong-Semantik und ein
enges auswählbares Diagnosevertragsgate bleiben die nächsten Vorbereitungen.
Ein neuer 192-Frame-Aufruf ist dafür keine automatische Pflicht.

Der Pi-Kriterienreview `571b1c4` trennt vorhandene v4.1.2-Adapterbelege von der
fehlenden Foundationintegration. Der Foundationlauncher wählt bislang immer
Codex; Pi braucht ein explizites Backendrouting mit eigener Quellen-, Node-/SDK-,
Kontext-, Ereignis- und Freezeidentität. Diese separate Implementierung ist
beauftragt. Zunächst werden synthetische Toolwirkungen, Abbruch und Policyfreeze
verglichen. Echte unabhängige Runs beantworten anschließend Effizienz- und
Qualitätsfragen; sie bleiben aktuell zurückgestellt.

Operations und Infrastruktur haben die konkrete O17-Lücke geschlossen, ohne
historische Laufpins umzudeuten. Die offengehaltene Fixturekorrektur und der
unabhängige Quellenvergleich machen die Aussage prüfbar. Beim O08-Review ist
positiv, dass der neue Reportingfehler vor jeder Spielausführung gefunden wurde;
der nächste Übergabestand muss Primärfehler und konservative Kosten auch bei
unvollständigem Ergebnis-/Terminalschreiben erhalten. Der Pong-Rawbufferfehler
zeigt erneut, warum die tatsächlich verarbeiteten Bytes gebunden werden müssen.
Für Pi ist die gezielte Foundationintegration der relevante Fortschritt;
eine weitere allgemeine SDK-Lektüre würde diese Lücke nicht schließen.

## Die acht verbleibenden Ziele

| Punkt | Nächster konkreter Schritt |
| --- | --- |
| O01 | Alle geplanten frischen unabhängigen Learner gemeinsam auswerten; neue Modellruns bleiben zurückgestellt. |
| O02 | Journalintervention mit tatsächlicher Manipulationsprüfung und mehreren Learnern je Arm messen. |
| O03 | Gemeinsamen No-Resume-Pilotvertrag samt genauer Runtime-, Kontext-, Evaluator- und Panelidentität abschließend binden; O17 bleibt optional. |
| O08 | Primärfehlerpfade korrigieren und prüfen, danach den festen Zweifallvergleich separat reservieren und auswerten. |
| O13 | Konkrete erlernte Fähigkeiten tatsächlich wiederverwenden oder kombinieren und Reichweite, Kosten sowie möglichen Nutzen kontrolliert prüfen. |
| O15 | Foundation-Pi-Anbindung mit gezielter synthetischer Konformitäts-, Abbruch- und Freezeprüfung abschließen; unabhängige Leistungsstudie separat. |
| O20 | Echter Modellfolgeaufruf bleibt nutzerseitig zurückgestellt; keine neuen Requests oder Authimporte. |
| O24 | Ausgewählte Pong-Bindungs-/Sensorsemantik und engen Diagnosevertrag qualifizieren; Vorbereitung und späterer Lernlauf getrennt halten. |

Belege: `research/jaxatari/analyses/workspace-seal-20261016/`,
`o17-workspace-seal-peer-review-20261016/`,
`kingkong-followup-root-preparation-20261016/`,
`pong-source-export-20261016/rawbuffer-fix/` und
`foundation-pi-gap-review-20261016/`. Der Importreceipt liegt unter
`diagnostics/report010-evidence-import.json`.
