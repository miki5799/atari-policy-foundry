# King Kong: fester lokaler Sechsphasenvertrag

Revision `kingkong-public-variation-six-phase-v1`, isoliert ab Foundation
`1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc`. Main/AGENT_START bleiben der
Koordinationseinstieg. Die erhaltene Rep1policy ist ausdrücklich Entwicklerinput
für diese Diagnose; es gibt keinen unabhängigen Learner. Vorbereitung, Broker,
Runtime, Sensor, Scoring, Storage und Worker bleiben Foundation-byteidentisch.
Kein O17/O18-/Familienport, kein Pongstart oder geänderter historischer Pilot.

## Fester Ablauf und Grenzen

Auswahl ist die chronologisch erste A3.2-Rep1policy
`jaxatari-kingkong-a32-sol61-xhigh-20261006-01`, unverändert SHA256
`cea5150c7bb9d703e93fd4ef379796464296ba913a516b63063e30c163c612be`.
Die Auswahl richtet sich nicht nach dem besten Return.

| Phase | Modus | Start |
|---|---|---|
| reference-policy-R | Referenzaktionen der Originalpolicy | R |
| reset-policy-R | Originalpolicy, neuer Worker und öffentlicher Reset | R |
| replay-R | Festes Referenzreplay | R |
| replay-A | Dasselbe Replay | A |
| repeat-replay-A | Dasselbe Replay wiederholt | A |
| replay-B | Dasselbe Replay, einzelner Fall | B |

Je Fall maximal1024 Entscheidungen/4096 native Frames, insgesamt24576,
repeat4/sticky0/Startup0. Fall120s und Serie600s sind operative Sicherungsgrenzen.
Das Replay wird direkt nach Phase1 exklusiv geschrieben, geflusht und fsync'ed,
einschließlich Verzeichnis. Vor jedem Replayfall muss derselbe Dateihash gelten.
Nach frühem Referenzende gilt NOOP-Padding; natürliche Enden werden nicht aufgefüllt.
R-Reset-/Replaybruch stoppt vor A/B, A-Reproduktionsbruch vor B. Jeder technische,
Trace-, Persistenz-, Buchhaltungs- oder Cleanupfehler stoppt weitere Fälle.
Kein Retry, Ersatz, Zusatzseed, Cache, Panelmittelwert oder automatische Erweiterung.

Der echte Client nutzt ausschließlich das exportierte öffentliche Environment
und startet keinen Broker. Original und Replay laufen über denselben gepinnten
PolicyProcess/Worker/ausdrücklichen Python3.12.14. Nur unveränderte öffentliche
`objects` und `episode_step` gehen an `act`; Koordinator, Seed, Historie,
Nativezustand, Zeit und Findings gelangen nicht in den Worker. Die Originalpolicy
wird nie im Koordinator importiert. Der Koordinatorclient ist selbst keine
behauptete Sandbox oder unabhängige Discovery.

Ein fsync-Journal speichert Schrittintent/Vorbeobachtung und danach separat
Nachbeobachtung, Aktion, Reward, Endklasse und echte bestätigte Frames. Eine
öffentliche Experimentrow trägt ausdrücklich `observation` als Input,
`next_observation` als Nachzustand und ein geprüftes Aktionsecho. Eine
fehlende Antwort behält `inflight_native_upper=4`. Dies ist ein Clientoberlimit,
kein erfundener tatsächlicher Charge. Root muss geschützte Brokerkosten,
Unsicherheit und Foldverbrauch auch nach Clientverlust autoritativ sichern.
Bestätigte natürliche Teilentscheidungen sind erlaubt; volle Horizonte verlangen
beide exakten Grenzen. Fehler-/Timeoutpräfixe erhalten keinen vollständigen
Return. Cleanupfehler löschen gültiges Gameplay nicht, verhindern aber Folgefälle.
SIGALRM begrenzt blockierenden Transport; ein laufender Brokerrequest kann nach
Clientverlust noch wirken. Eine qualifizierte äußere Rootbegrenzung bleibt nötig.

Die Auswertung nennt erste öffentliche und erste Bomb/MagicBomb-Abweichung unter
gleichen Aktionen. Relevante Variation benötigt außerdem horizontale Boxdistanz
≤40 und vertikale≤24 Pixel sowie eine folgende gemeinsame öffentliche Beobachtung.
Princess-/HUD-only zählt nicht als Bombenvariation. Das ist eine Expositionshilfe,
kein Kollisions-, Anpassungsnutzen- oder Notwendigkeitsbeweis. R und A werden
reproduziert; B bleibt ein einzelner Diagnosefall. Fehlende Exposition beendet
die Frage in diesem Umfang ohne spontane Verlängerung.

## Noch durch Root einzufrieren und zu reservieren

Ohne Argumente zeigt `runner.py` nur den Plan. `--execute` erfordert alle
expliziten Pfade, die festen Felder aus `contract.validate_binding`, einen neuen
Rootreceipt und einen committed Main-Ledgereintrag. Der Client reserviert nichts.

- Sauberer genauer Diagnosecommit, Runner/Contract/Policy/Process/Worker/Python-
  bytes sowie sechs öffentliche Dateien und Capsulemanifest.
- Runtime-Dateimanifest mit absoluten `files`/SHA256, einschließlich Broker,
  Runtime, Projection, Sensor, Worker und tatsächlicher KingKong-Nativequelle.
- Loadingmanifest mit `files` und vier `trees`-Rollen `upstream`, `sprites`,
  `site_packages`, `python_stdlib`; je `path`, `sha256`, `entries` aus
  `contract.tree_identity`. Alle Dateien/Bäume werden vor/nach der Serie geprüft.
  Root muss tatsächliche Ladeabdeckung/Umgebung prüfen; Rollennamen allein sind
  kein Nachweis. Verzeichnissymlinks lehnt der Helper ab; eine passende weitere
  Closure ist vorher nötig. Systembibliotheken bleiben eine erklärte Hostgrenze.
- Root-Runtimequalifikation mit übereinstimmenden Identityfeldern,
  `status=qualified`, `verified_before_execution`, `policy_isolation_verified`,
  `loading_coverage_verified` jeweils true.
- Drei neue Explorationseeds R/A/B nach Main-/Registry-/Quellenabgleich;
  optionale geschützte Guards bleiben unbenutzt. Der Bindinghash muss im
  committed Mainledger als `reserved-unused` stehen.
- Root konsumiert vor Start die Registryreservierung. Sein Ausführungsreceipt
  trägt `claim_state=consumed-before-attempt`, absolutes `client_output`,
  `binding_sha256`, `reservation_sha256`, `diagnostic_id`, `model_requests=0`,
  `authentication_imported=false`, `canonical_ledger_path`,
  `canonical_ledger_commit`, `canonical_entry_key`. Daneben erzeugt der Client
  exklusiv `.client-claim.json`, sodass dieser Receipt nicht erneut nutzbar ist.

Der allgemeine Supervisor darf nicht unbesehen gestartet werden: diese Diagnose
hat keinen Learner und keine automatische finale Evaluation. Root prüft später
den vollständigen echten Broker-/Export-/Closure-/Kostenpfad separat.

## Getrennte0-Framequalifikation

Erst Sourcecommit, dann neuer Ordner mit `qualify.py --output ... --policy
<Originalfreeze> --python <Pin>`. Der Qualifikator prüft einen tatsächlichen
deaktivierten Export und reale isolierte Original-/Replayworker. Alle Reset-/
Stepdaten kommen von einer ausdrücklich synthetischen Runtime. Das echte
exportierte Environment, die Mailbox und der echte Broker/Experimentsserializer
werden gemeinsam ausgeführt, während ausschließlich der synthetische Runtime-
Ersatz Nativeimporte/Frames verhindert. Gegenfälle
für Resetbruch, fehlende Antwort, Replaypersistenz und Metadaten erhalten Fehler.
Ein Fehllauf schreibt `QUALIFICATION.json`; neue Versuche erhalten neue Ordner.
Keine Nativeframes/-resets, echte Reservierungen, Auth-/Provider-/Modellzugriffe,
vollständige Live-Ladeclosure, wirksame Spielvariation oder Policyvorteile folgen
aus dieser lokalen Qualifikation.
