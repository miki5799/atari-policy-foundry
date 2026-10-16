# Entwicklungsbericht 008 — 16. Oktober 2026

**18 von 27 Punkten sind im jeweils erklärten Umfang verifiziert; neun bleiben
offen.** O07 erhält jetzt den fehlenden endlichen nativen Variationsbefund.
Die einmalige King-Kong-Diagnose ist vollständig abgeschlossen. O27 erfüllt
mit der übernommenen begründeten Kernauswahl sein Planungsziel. Der konkrete
Seaquest-Checkpoint-Probe ist implementiert und lokal qualifiziert; sein echter
Spielnachweis ist an diesem Berichtsschnitt noch nicht ausgeführt.
Der [Entwicklungsplan](../../../analyses/harness-open-points-20261014/DEVELOPMENT_PLAN.md)
und das [Statusregister](../status.json) behalten sämtliche intendierten Ziele.

Seit Bericht007: **24.576 neue Spielframes**, vollständig charged, observed und
completed; **0 unsichere Frames, 0 Modellinferenz, 0 Authimporte und 0 neue
Learner-Runs**. Fünf Seeds wurden verbindlich reserviert: drei tatsächlich
verwendete Entwicklungsstarts und zwei weiterhin unbenutzte Schutzstarts.
Zusätzlich gehören zwei tatsächlich isolierte0Frame-Qualifikationsworker vom
15.10. zu diesem Nachtrag; die native Serie erzeugte sechs Policyworker.
Toy-/Serializerrechnung ist kein Spielframeverbrauch. Es bleibt bei lokalen
Tests und höchstens1 Mio. Lernframes je Learner-Run; echte Providerdiagnosen
und unabhängige Modelllearner sind weiterhin zurückgestellt.

## King Kong: Reproduktion und relevante Startvariation gemessen

Client `5eef312` und Rootdriver `8758595` verwenden unveränderte Foundationbytes,
die chronologisch erste Rep1-Policy und ausschließlich öffentliche Policyinputs.
Freeze03 bindet ausgewählte Quellen, vier Paket-/Asset-/Stdlibbäume, tatsächliche
Verzeichnisaliases und statische arm64-Ladeabhängigkeiten. Die separate
Qualifikation auf `7446cfd` erzeugte zwei normale Seatbeltworker; alle vier
Datei-/Netzwerk-/Prozess-Denials verlangten jeweils `PermissionError`.
Ein selbstkonsistenter verkleinerter Ersatzfreeze wurde vor Import/Workerstart
abgelehnt. Frühere fehlgeschlagene Freezes und die Zwischenaliaslücke bleiben
historisch erhalten; kein dynamisch vollständiger Hostsnapshot wird behauptet.

Forschung prüfte die Inputs unabhängig auf `7e20ad3`; Betrieb prüfte aktuellen
Verbrauchsstand, geänderte Branch-/Ergebnisdaten, Originalrepos und den exakten
Allocator auf `c18c9de`. Die SharedRegistry wurde unter ihrem bestehenden
exklusiven Lock per Hash-/Zählervergleich atomar um Seeds100001798..100001802
erweitert. Der kanonische Reservierungseintrag wurde vor jeder Spielwirkung auf
`5d193c7` committed; danach wurde die separate Rootauthority versiegelt und
lesend geprüft. Die vorhandenen Nutzeränderungen in PROJECT_STATE blieben
nachweislich erhalten. Der Registryclaim konsumierte den Versuch vor Wirkung.

| Phase | Seedlabel | Entscheidungen | Native Frames | Begrenzter Return | Ende |
| --- | --- | ---: | ---: | ---: | --- |
| Beobachtungsabhängige Originalpolicy | R | 1.024 | 4.096 | 475 | Horizont |
| Policy nach Reset | R | 1.024 | 4.096 | 475 | Horizont |
| Eingefrorenes Aktionsreplay | R | 1.024 | 4.096 | 475 | Horizont |
| Dasselbe Aktionsreplay | A | 1.024 | 4.096 | 0 | Horizont |
| Wiederholung desselben Replays | A | 1.024 | 4.096 | 0 | Horizont |
| Dasselbe Aktionsreplay | B | 1.024 | 4.096 | 50 | Horizont |

Die drei R-Traces sind exakt gleich, ebenso die beiden A-Traces. Alle
Replayvergleiche teilen1.024 ausgeführte Aktionen und1.025 Beobachtungen.
Der erste öffentliche Unterschied bei Beobachtung90 betrifft allein Princess;
der erste Bombenunterschied liegt bei152. Der vorab festgelegte relevante Fall
verlangt unterschiedliche Bomb/MagicBomb-Boxen, Spielerabstand dx<=40/dy<=24
und mindestens eine gemeinsame Folgebeobachtung. Er tritt auf A erstmals bei336,
auf B bei352 auf, jeweils mit dx0/dy24 und folgender Aktion NOOP. Root rechnete
diese Geometriebeispiele zusätzlich aus den Rohdaten nach.

Alle sechs Phasen enden am gemeinsamen Entscheidungshorizont; keiner dieser
Returns wird als natürliche Episode ausgegeben. Das äußere beobachtete
Host-/Workergruppenfenster betrug124,97s bei vorab120s je Fall/600s Serie.
Bekannte Prozessgruppe leer, Quellen-/Loadingnachprüfung unverändert,
6.144 Budgetzeilen vollständig settled/checkpointed. Beide geschützten Folds
bleiben verbraucht0. Es gab keine Verlängerung, Ersatzseeds oder Wiederholung.

**O07 ist im versionierten endlichen Umfang erfüllt:** Der frühere
Kangaroo-Befund beschreibt Identität im erreichten Horizont; King Kong zeigt
hier wirksame Bombenvariation bei reproduzierbaren festen Aktionen. B wurde
nur einmal untersucht. Daraus folgen weder globale Seedvielfalt noch
unabhängige Learnerstreuung. **O08 bleibt offen:** Die geschlossene Originalpolicy
wurde ausschließlich auf R ausgeführt. Ein Anpassungsvorteil gegenüber Replay
auf A/B wurde nicht gemessen. O24 erhält tatsächliche King-Kong-Bindungsevidenz;
weitere ausgewählte Mechanikfälle und beauftragte Lernruns bleiben getrennt.

[Root- und Kostenreview](../diagnostics/kingkong-native/ROOT_NATIVE_REVIEW.json),
[tatsächlicher Rootreceipt](../diagnostics/kingkong-native/ROOT_RESULT.json),
[Vorbereitungs-/Reservierungsbelege](../diagnostics/kingkong-native/README.md).
Die unabhängige Rohdatenanalyse hält ihren eigenen Quellpin und die komprimierten
Originale getrennt von den Rootabrechnungs- und Runtimebelegen.

## Kernauswahl als begründete Planungsentscheidung übernommen

O27 verlangt eine Entscheidungsmatrix mit Gründen und Revisionsanlässen. Die
unabhängige [Neun-Spiele-Matrix](../../../analyses/kingkong-six-phase-analysis-20261016/PLAN_IMPACT.json)
ist übernommen: King Kong bildet den Kern für den ersten internen
Journal-/Komponentenpilot und die getrennte O08-Frage. Pong ergänzt später
einen gezielten reaktiven Fall; seine Bindung ist noch nicht bereit und bleibt
O24. Donkey Kong ist eine optionale, gesondert zu begründende Learnerreplikation.
Seaquest/Kangaroo behalten ihre gezielten Mechanik-/Reproduktionsfragen;
Ms. Pac-Man, Frostbite, Asterix und Montezuma werden mit konkreten Gründen und
Revisionsanlässen zurückgestellt beziehungsweise ausgeschlossen.

Jeder Eintrag nennt Forschungsfrage, Variation, Runtimebereitschaft, Kosten,
Grenzen und Trigger für eine neue Entscheidung. Der bestehende Sechs-Spiele-
Kohort bleibt explorativ. Die Auswahl ist ein erfülltes Planungsziel und kein
abgeschlossener Pilot; passende Runtime-/Evaluatorgleichheit bleibt O03.
Es entsteht keine externe ALE-Leistungsbehauptung.
[Rootübernahme](../diagnostics/kingkong-native/O27_ROOT_ADOPTION.json).

## Seaquest: echter Prozesscheckpoint gezielt vorbereitet

Die statische Prüfung auf unverändertem `c086/f0e5` fand bereits den vollständigen
interaktiven Zustand: nativer PyTree samt Spiel-RNG, Sticky-RNG, Wrapperzustand,
Sitzungen, History, Budget und ursprüngliche Deadline. Ein frisch geöffneter
Runtimezustand wird erst bei der nächsten Sessionaktion aktiviert. Ein neuer
Stateadapter wäre ohne belegte Fehlstelle nicht begründet.

Der implementierte vertrauenswürdige Probe vergleicht eine ununterbrochene
Referenz mit Prozessverlust nach acht committed Entscheidungen und acht weiteren
Entscheidungen nach Reopen. Insgesamt höchstens128 echte Frames,64 je Arm,
repeat4/sticky0, derselbe ausdrücklich wiederverwendete Entwicklungsseed,
geschützte Folds unbenutzt. Er verwendet die echten exportierten Environment-/
Lab-APIs, Broker, SQLite und Serializer. Der Hook hält ausschließlich nach
`durable.complete` vor der Mailboxantwort an; die ursprüngliche Request-ID muss
ohne zusätzliche Wirkung/Kosten ihre gespeicherte Antwort erhalten. Private
Fingerprints prüfen alle PyTreeblätter einschließlich RNG, dtype, shape und
weak_type, ohne Rawprivatzustand in die Kapsel zu geben. Kein öffentlicher
clone/restore-Zugang und kein Modell-/CLI-/Policyprozess wird ergänzt.

Der Toy-/JAX-Serializerfall auf `35c6a57` besteht mit32 Prefixeinheiten,
8 Entscheidungen/9 Historyzeilen und64/16/17 nach dem Suffix je Arm. Reopen,
Session, Branch, ursprüngliche180s-Deadline und sechs Toyzustandsblätter bleiben
gleich; derselbe Receipt erzeugt keine neue Reservation. Das sind128 synthetische
Einheiten und0 echte Spielframes. Spätere Freeze-/Fehlermetadatenkorrekturen
behalten eigene Quellen; Common/API/Worker/Fingerprint/Client bleiben unverändert.

Betriebsreview fand zwei reale Fehlerpfade: Kosten aus einem SQLite-Snapshot
dürfen ohne erfolgreiche Armabrechnung und bestätigtes Rootende nicht als exakte
Gesamtframes erscheinen; beschädigte Armresultdateien dürfen den Primärfehler
nicht überschreiben. Die engen Korrekturen auf `f4d7f68`/`27e9056` sind mit
Metadatengegenfällen und unabhängigem Source-Review geprüft. Der echte
Seaquest-Nachweis, sein vollständiger Freeze und die verbindliche Reservation
bleiben ausstehend. Das erweitert keine allgemeine Orphan-/Naturalclosureaussage.

## Erhaltener Kernelversuch und kritischer Teamreview

Der separate libproc-Ansatz scheiterte bereits bei der ersten Metadatenabfrage
vor eigenem Kindprozessstart an EPERM. Es gab0 Kinder, Signale und Spielframes;
die betroffene fremde Prozessidentität bleibt unbekannt. Die Komponente bleibt
geparkt und unqualifiziert. Gemockte ABIprüfungen ersetzen keine tatsächliche
Hostverfügbarkeit. Der echte Spielcheckpoint verwendet weiterhin die bewährte
c086-Basis; es gibt keinen Kernelretry und keine Lockerung der Eigentumsprüfung.
[Rootreview](../diagnostics/kernel-snapshot-attempt01/ROOT_REVIEW.json).

Betrieb verdient Anerkennung für den inkrementellen Verbrauchsbeleg und die
beiden konkreten Fehlerpfade: Sie führten zu prüfbaren Korrekturen ohne weitere
Spielframes. Forschung trennte irrelevante Princessvariation, Bombenvariation und
den vorab relevanten Nähefall. Ihr erster neuer Analyzer scheiterte allerdings
an einer falschen Annahme über das alte Producerformat. Der erhaltene Fehler,
der enge Formatfix und genau eine korrigierte Read-only-Auswertung derselben
Rohdaten sind separat zugeordnet. Das war eine Analysereparatur, kein erneutes
Gameplay. Künftig muss ein synthetischer Producerfall die tatsächliche alte
Schemaform enthalten. Infrastruktur vermied einen unnötigen Restoreadapter und
isolierte die neue Diagnose von der gescheiterten Kernelkomponente. Ihre
Reportingfehler zeigen zugleich den Wert unabhängiger Fehlerpfadreviews.
Root verantwortete die tatsächliche Allokation, committed kanonische Reihenfolge,
Ausführung, Kosten-/Geometrieprüfung und Erhaltung fremder Änderungen.

Als Nächstes folgt der begrenzte echte Seaquest-Checkpoint nach seinem eigenen
Freeze und seiner Reservation. Für O08 ist eine gesondert erklärte geschlossene
Policy-/Replaypaarung unter bereits nachgewiesener Variation sinnvoll. O27 ist durch die übernommene Auswahlmatrix erfüllt; keine automatische
Serie oder Horizonterweiterung. O01/O02/O03/O13/O15/O17/O20/O24 behalten
zusammen mit O08 ihre noch fehlenden Ziele. Reale Modellvergleiche beginnen
weiterhin erst nach einer späteren Änderung der lokalen Testbeschränkung.
