# Entwicklungsbericht 009 — echter Spielcheckpoint und nächste Integration

Stand: 16. Oktober 2026. Das Entwicklungsprogramm bleibt aktiv. **18 von 27
Punkten sind im jeweils erklärten Umfang verifiziert; neun bleiben offen.**
Dieser Bericht ergänzt einen erfolgreichen echten Seaquest-Checkpointtest,
seine unabhängige Auswertung und konkrete Vorbereitungen für O08 und O24.
Die Freigabe bleibt **nur lokale Tests**. Neue Learner-/Providerinferenz und
Authimporte wurden nicht ausgeführt. Die Grenze bleibt 1 Mio. Lernframes je
Learner-Run; kleinere Piloten und Diagnosebudgets werden separat ausgewiesen.

## Ergebnis und tatsächlicher Aufwand

Eine vorab reservierte, einmalige Seaquest-Diagnose hat exakt **128 native
Spielframes** verbraucht. Die Referenz läuft ohne Unterbrechung; der zweite Arm
wird nach verbuchter Wirkung, aber vor Veröffentlichung der Antwort beendet und
in einem neuen Brokerprozess fortgesetzt. Beide verwenden absichtlich denselben
frischen Entwicklungsstart 100001803. Dies sind zwei Reproduktionsarme, keine
unabhängigen Learner oder unabhängigen Validierungspanels.

| Arm | Tatsächliche Frames | Entscheidungen | Historyzeilen | Zustand am Unterbrechungspunkt |
| --- | ---: | ---: | ---: | --- |
| Referenz | 64 | 16 | 17 | 32 Frames / 8 Entscheidungen / 9 Historyzeilen |
| Abbruch und Wiederaufnahme | 64 | 16 | 17 | derselbe verbuchte Prefix, danach 8 weitere Entscheidungen |

Charged, execution-observed, completed und öffentliche History zählen jeweils
dieselben Frames. Unsicherheit und offene Budgetreservierungen sind null.
Die SQLite-Belege enthalten **zwei 32-Frame-Stepsrequests pro Arm**; die 16
Entscheidungen sind keine 16 einzelnen Requests. Beide kurzen Ausschnitte haben
Return 0 und enden mit lebender Session. Daraus folgt keine Aussage über
natürlichen Episodenabschluss, Finalreturn oder eine bessere Spielpolicy.

Der wiederhergestellte Spielzustand einschließlich RNGs stimmt mit dem bereits
verbuchten Prefix überein. Die unveränderte ursprüngliche Request-ID erhält
dieselbe vollständige Antwort; dabei entstehen weder weitere Wirkung noch
weitere Budgetbuchung. Session, Branch, Reservierungen, Historyposition und
ursprüngliche absolute Frist bleiben innerhalb des fortgesetzten Arms erhalten.
Alle öffentlichen Spielwerte und Verläufe sowie die privaten Zustandsfingerprints
nach Prefix und Suffix stimmen zwischen den Armen überein. Die unabhängige
Auswertung hat die Digeststruktur aller 33 Zustandsblätter erneut geprüft.
Private Pickle-Zustände wurden weder dafür geladen noch veröffentlicht.

Fünf eigene Kindprozessroots wurden abgewartet: vier mit Exitcode 0, der gezielt
beendete ursprüngliche Broker mit SIGKILL/−9. Die Aussage betrifft diese bekannten
vertrauenswürdigen Prozesse. Es gibt keine Behauptung über unbekannte Prozesslinien.
Die drei Brokerinstanzen und zwei Clients verwenden den unveränderten tatsächlichen
Broker, die öffentliche Environment/Lab-Schnittstelle und den echten Serializer.

Seit Bericht 008 neu: 128 Spielframes, drei reservierte Seeds, null Learner-Runs,
CLI-Starts, Loopbackrequests oder Forschungs-Modellaufrufe. Die geschützten Seeds
100001804/100001805 bleiben ungenutzt. Frühere King-Kong-Kosten von 24.576 Frames
bleiben ihrem eigenen Ledgereintrag zugeordnet und werden hier nicht erneut
verbraucht oder als neue Evaluation gezählt.

## Quellen, Reservierung und Startprüfung

Die tatsächliche Probe bleibt sauber auf `7252985`, Diagnosecode `27e9056` auf
Runtimebasis `c0866fc`. Common/Runtime/Public-API wurden für diese Diagnose nicht
verändert. Der enge Rootwrapper ist separat auf `e6af6f9` gepinnt; seine lokale
Metadatenevidenz liegt auf `19958a0`, der unabhängige Source-/Authorityreview auf
`a11d7a1`. Die frühere fehlgeschlagene libproc-Komponente bleibt unverändert geparkt.

Der Freeze `b8771eb4…` bindet 18.127 Pfade. Die tatsächlichen Prüfungen vor jedem
der beiden Arme und nach dem Lauf vergleichen zusätzlich die vollständige gewählte
Dateimenge, die deklarierten Verzeichnisverknüpfungen, 18.053 aufgelöste Ladepfade,
sieben externe Bibliotheken samt ihren sieben tatsächlichen Ladepfaden, den
ursprünglichen Venv-Aufruf, Pythonbinary, Konfiguration und 49 Quelldateien.
Alle drei Prüfungen bestanden. Die endliche statische Ladeabdeckung wird dadurch
nicht zu einer atomaren oder vollständigen Host-/dyld-/dlopen-Garantie erweitert.

Vor dem Lauf erfolgte die Reservierung unter dem vorhandenen exklusiven
Registrylock mit exakter Zustandsprüfung. Der kanonische Main-Eintrag wurde als
`24c6bf8` committed und lokal synchronisiert, bevor Spielframes ausgeführt wurden.
Danach folgten dauerhafte Rootabsicht, Registryclaim, finales Binding und finale
Freigabe in einer Reihenfolge ohne gegenseitigen Hashzyklus. Der Wrapper erzeugt
vor der Wirkung einen exklusiven dauerhaften Versuchseintrag. Er erlaubt keinen
zweiten Start desselben Versuchs. Es gab weder Wiederholung noch Ersatzstart.

Binding, Registry, Mainledger und Reservation blieben während beider Arme gleich.
Erst nach Prozessende, erfolgreicher Nachprüfung und Kostenrekonstruktion wurde
die Registry von Claim-SHA `8f8f1b85…` auf Terminal-SHA `b149eaa0…` aktualisiert:
147 Runrecords, nächster Seed 100001806. Diese erklärte Terminalmutation ist kein
Bindingdrift und keine weitere Evaluation. Das Ledger führt die 128 Frames einmal
im Ausführungseintrag; dieser Bericht verweist auf ihn.

Root hat die rohen JSON-/SQLite-Beziehungen selbst nachgerechnet. Ein erster
rein lesender Analyseaufruf erwartete irrtümlich 16 statt zwei SQL-Reservierungen
pro Arm und scheiterte an dieser Annahme. Die korrigierte Analyse und dieser
Analysefehler sind separat erhalten; die Spielausführung wurde nicht wiederholt.
Die unabhängige Analyse `895a8f9`/Evidenz `c4e37a4` bestand separat. Root prüfte
13 portable Dateien und neun verlustfreie Kopien der ursprünglichen JSON-Bytes.

Belege:

- `diagnostics/seaquest-checkpoint-native/ROOT_NATIVE_REVIEW.json` sowie Claim-,
  Reservierungs-, Wrapper- und Terminalreceipts;
- `research/jaxatari/analyses/seaquest-committed-checkpoint-analysis-20261016/`;
- `research/jaxatari/analyses/seaquest-checkpoint-bytefreeze-20261016/` und
  `seaquest-checkpoint-preflight-review-20261016/`.

## Bedeutung für O17 und weitere Vorbereitungen

Der bislang fehlende echte interaktive JAX-Spielcheckpoint ist jetzt konkret
belegt. Zusammen mit den bereits tatsächlichen lokalen CLI/Loopback/Toy-Fällen
auf `c0866fc` besteht eine komponentenweise Belegkette für Session-/Budget-/Fold-
und Wirkungswiederaufnahme. Der ursprüngliche Plan verlangt dafür weder eine
universelle Prozessliniengarantie noch die Wiederherstellung privater asynchroner
Policyworker. Nicht fortsetzbare Evaluationsjobs dürfen mit Policyidentität,
Seeds/Fold, Prefix und Kosten terminal abgebrochen werden; sie werden nicht
automatisch nochmals ausgeführt oder zu Finals weitergeführt.

**O17 bleibt vorerst offen wegen einer konkreten Vertragslücke:** Die vorhandene
Wiederaufnahme nutzt dieselbe Capsule in place. Mutable `policy.py` und weitere
Learnerdateien sind noch nicht durch einen Pausezustand gebunden. Die Annahme,
dass währenddessen niemand diese Dateien verändert, erkennt eine Änderung nicht.
Als nächster enger Schritt wird deshalb der veränderliche Arbeitsbereich am
Pausecheckpoint versiegelt und vor dem Neustart geprüft. Die Prüfung soll das vollständige Dateiinventar der Capsule binden; pauschale
Ausnahmen für Mailbox oder lokale Werkzeuge wären dafür ungeeignet. Abweichung
soll die Wiederaufnahme verweigern und ihre Belege erhalten. Dafür ist kein neuer
pauschaler CLI+Spiel- oder Hostvollständigkeitstest vorgesehen.

Für **O08** liegt auf Quelle `276f06f` mit Evidenz `37e3bc7` eine additive
Vorbereitung vor: dieselbe ursprüngliche
King-Kong-Policy läuft geschlossen auf den ausdrücklich wiederverwendeten
diagnostizierten Starts A/B. Genau zwei zusätzliche Fälle mit höchstens insgesamt
8.192 Frames werden gegen die bereits eingefrorenen Replayfälle verglichen.
Policy, Replay, Startrollen und Horizonte werden nicht nachgebessert. Gleiche,
bessere oder schlechtere Returns und fehlende Reaktionen sind gültige Befunde.
Dieser Zusatzlauf ist nicht reserviert oder ausgeführt. Der noch erforderliche
enge Rootadapter wird separat auf die zwei Fälle gebunden; alte Sechsphasen-
Qualifikationen werden nicht umetikettiert.

Für **O24** ist Pong gemäß O27 die ausgewählte reaktive Erweiterung. Quelle
`a295c79`, Evidenz `b442144`, liefert einen expliziten, deaktivierten Opt-in-Export
mit sechs öffentlichen Dateien. Vier gezielte lokale Checks bestehen: Export-
und Foldgrenzen, alle 18 Aktionsübersetzungen, vorhandener Decoder mit synthetischen
Objekten und Verweigerung bei Quelldrift. Die Spielanleitung wurde gegen die
gepinnten nativen Quellen korrigiert: Der Ball bewegt sich ohne FIRE; FIRE kann
einen Spielerkontakt beschleunigen, RIGHT/LEFT bewegen den Schläger auf/ab.
Das sind Sourcebefunde, keine neuen nativen Trajektorien. Normaler Launcher und
Foundationruntime bleiben unverändert. Die vorgeschlagenen 192 Frames sind
unreservierte Metadaten; ein geeigneter vorhandener Beleg kann einen Probeaufruf
überflüssig machen. Der größere reaktive Vergleich ist eine getrennte Frage.

## Kritische Bewertung und nächste Reihenfolge

Das Team hat den tatsächlichen Übergang zwischen verbuchter Wirkung und
ausstehender Antwort geprüft und negative Fälle sichtbar gehalten. Besonders
nützlich waren die konkreten Reviews zu konservativer Fehlerabrechnung,
Erhaltung des ursprünglichen Fehlers, Dateimengen-/Aliasprüfungen vor beiden
Armen und identischen Hash-/Parsebytes. Root korrigierte zusätzlich die fehlende
Diagnose-ID im Binding vor jeder Ausführung. Die anfangs fehlerhafte temporäre
Pfadform in einem Wrapper-Metadatentest bleibt mit der einzelnen betroffenen
Fixturekorrektur erhalten; erfolgreiche Checks wurden nicht pauschal wiederholt.

Die Infrastrukturarbeit liefert einen nachvollziehbaren Fortschritt: Der enge
Wrapper prüft beide Arme tatsächlich, und der Pong-Export bleibt ausdrücklich
deaktiviert. Für die nächste Übergabe sind aktuelle Schnittstellen- und
Quellpins entscheidend; eine frühere Qualifikation darf nicht still auf einen
neuen Rootadapter übertragen werden.

Research hat die Rohzustände unabhängig rekonstruiert und für O08 einen
begrenzten Vergleich mit der ursprünglichen Policy vorbereitet. Der Review
fand dabei eine konkrete Hash-/Parse-Doppelöffnung; die Korrektur und zwei
Dateiaustausch-Gegenfälle sind separat erhalten. Das ist als behobener
Implementierungsfehler zu werten, nicht als zusätzlicher Spielbefund.

Operations hat die ursprünglichen O17-Ziele erneut gegen die Quellen geprüft.
Die anfängliche Annahme, die unveränderte Capsule könne als Betriebsvoraussetzung
genügen, wurde ausdrücklich korrigiert: Eine unbemerkte Policyänderung wäre
genau das vom Ziel ausgeschlossene Risiko. Der vorgesehene Dateiseal soll
diese konkrete Lücke schließen, ohne neue allgemeine Abnahmekriterien einzuführen.

Die verbleibenden neun Ziele sind weiterhin klar getrennt:

| Punkt | Konkrete nächste Arbeit beziehungsweise Grenze |
| --- | --- |
| O01 | Frische unabhängige Learner nach dem festgelegten Studiendesign; Modellruns bleiben vom Nutzer zurückgestellt. |
| O02 | Echte Manipulationsprüfung und Journalvergleich; lokale Vorbereitung ersetzt keine Learnerablation. |
| O03 | Exakten gemeinsamen No-Resume-Pilotvertrag für Runtime, Kontext, Evaluator und Panels fertig binden. Optionales O17-Resume ist keine neue Voraussetzung dieses Piloten. |
| O08 | Engen Zweifall-Rootadapter prüfen, eigene Ausführung mit absichtlicher Startwiederverwendung reservieren, danach gepaarte Traces/Returns auswerten. |
| O13 | Technisch vorbereitete eigene Fähigkeiten tatsächlich wiederverwenden und ihren Nutzen beziehungsweise Planungsaufwand messen. |
| O15 | Pi-Lebenszyklus und ausgewählte Foundationkomposition vervollständigen; tatsächlicher Harnessvergleich bleibt getrennt von SDK-/Fauxbelegen. |
| O17 | Mutable Learnerdateien am Pausezustand binden und Drift vor Wiederaufnahme verweigern; vorhandene echte Spiel-/CLI-Komponentenbelege weiterverwenden. |
| O20 | Echter Modellfolgeaufruf bleibt zurückgestellt; keine Requests oder Authimporte aufgrund dieses Berichts. |
| O24 | Pong-Vorbereitung unabhängig prüfen und kleinsten noch fehlenden öffentlichen Semantik-/Ausführungsvertrag auswählen; kein automatischer Lernlauf. |

Die nächste lokale Reihenfolge ist O17-Dateibindung, O08-Rootadapter und gezielte
Pong-Qualifikation. Modellabhängige Studien bleiben vorbereitet. Weder ein
geändertes Testziel noch eine zurückgestellte Funktion zählt dadurch als erfüllt.
