# O18: lokaler Telemetrievertrag v2

Basis ist A3.2-Speicher/Recovery `4827d46`; diese koordinierte Wartung übernimmt
das Onboarding aus `main@03d51eb`. `main` bleibt Koordinationseinstieg, die
Scaffoldfamilien bleiben getrennt. Scoring `0e7c8b3` wird nicht implizit
übernommen. Es gibt keine neuen Modelle, Authimporte, externen Requests,
Simulatorframes oder Reservierungen.

`foundry-event-v2` enthält Stream-ID/Sequenz, Runtime-Metadaten mit Identitätshash,
Beobachtungsgrenze, Korrelations-IDs, Ereignis- und Erfassungsuhr sowie einen
Whitelist-Budgetstand. Monotone Uhren gelten nur in ihrem expliziten Stream.
Bei importierten CLI-Events ohne Quellzeit bleibt die Ereignisuhr unbekannt;
Erfassungszeit ist keine rekonstruierte historische Laufzeit.

Grenzen sind `native_cli`, `sdk_call`, `http_attempt`, `explicit_projection`,
`broker_dispatch` und `coordinator_run`.
Ein Turn wird kein Providerrequest. Der Pi-Stream-Callback ist ein SDK-Aufruf,
kein Beweis aller HTTP-Versuche. HTTP-Versuche werden ausschließlich durch
einen explizit verwendeten Transportobserver gezählt. SDK-/CLI-Usage behält
ihre Herkunft; synthetische SDK-Tokenmaße werden keine reale Providerusage.
Fehlende Felder sind `null`, niemals erfundene Nullen. Zeichen, UTF-8-Bytes,
Tokens, Frames und Wandzeit sind eigene Maße.

Ein Ereignis hat die Felder `schema`, `run_id`, `stream_id`, `sequence`,
`type`, `boundary`, `observation`, `runtime`, `recorded_clock`, `event_clock`,
`correlation`, `budget`, `usage`, `source_ref` und `details`. Zum Beispiel trägt
ein `effect_replayed` bei `boundary=broker_dispatch` die ursprüngliche
`correlation.request_id`, `details.outcome=uncertain` und einen Budgetstand
mit Charge4/observed4/completed0/uncertain4. Die Usage-Metriken sind dabei
unbekannt; die Framezahlen sind synthetische Toy-Einheiten des Gegenfalls.

Der Pi-Writer berichtet `input` als eigenes SDK-Maß; der gepinnte Responses-
Adapter zieht Cache-Read/-Write vom inklusiven Provider-Input ab. Der Import
bewahrt dieses Feld deshalb als `uncached_input_tokens` und nennt es nicht
stillschweigend CLI-`input_tokens`. Inklusiver Input bleibt dort unbekannt;
synthetische Faux-Cachewerte werden nicht als reale Providerkosten abgeleitet.

Request, Retry, explizite Kontextprojektion/Compaction, Tooltransport,
Dispatch-/Reply-Checkpoint und Mailboxpublikation sind eigene Ereignisse.
`effect_committed` bedeutet den gespeicherten Dispatch-/Reply-Checkpoint,
keinen Abschluss aller eventuell asynchron gestarteten Episoden. Replay
liefert eine gespeicherte Antwort ohne erneuten Dispatch. Ein unterbrochener
Receipt kann terminal ungewiss bleiben; Charge und beobachtete Arbeit werden
dadurch nicht als abgeschlossener öffentlicher Effekt ausgegeben.

`supervisor_finished` beobachtet den Koordinatorabschluss nach Cleanup und
Archivierung mit getrenntem Learner-, Gameplay- und Reportingstatus. Das ist
kein synthetischer Erfolg bei einem nativen Turnende. Fehlende Statusfelder
bleiben unbekannt. Der Budgetstand gehört weiterhin zur Lernphase; er ist kein
nachträglich erfundenes Finalbudget. Scheitert nur dieser abschließende
Logeintrag, wird ein Reportingfehler bestmöglich im Status vermerkt; Gameplay
und die ursprüngliche Exception werden dadurch nicht umgedeutet.

Der minimale Abschlussnachweis rekonstruiert den tatsächlichen FakeBroker-
Ablauf (committed Reply, fehlende Mailboxantwort, gleiche ID nach Reopen), den
Settlement-/Checkpoint-Gegenfall, synthetische Retry-/Compaction-/Fehlerpfade
und unveränderte vorhandene CLI0.160-/Pi1.0.2-Transportbelege. Rekonstruierte
Usage wird mit beobachteter Usage, Brokerstände mit dem autoritativen Ledger
verglichen. Doppelte Wirkungen und unzulässige Usageaddition werden abgewiesen.

Die Instrumentierung enthält keine Commands, Argumente, Antworten, Request-
bodies, Headers, Fehlermeldungstexte oder Fold-/Evaluationsdaten. Telemetrie
liegt privat. Ihr Ereignisstrom ersetzt kein Budgetledger: ein Crash kann
zwischen DB-Commit und Logeintrag liegen. Fehlende Logereignisse bleiben eine
Beobachtungslücke. Schreibfehler stoppen die instrumentierte Verarbeitung;
bereits committed Wirkungen werden nicht zurückgerollt oder automatisch
wiederholt.

Ein Broker-Logfehler setzt terminalen Poisonzustand. `TelemetryFailure` trägt
die ursprüngliche Exception als Cause und verlässt normale Requestcatcher;
weitere Polls, Dispatches, Reservierungen und Async-Scheduling/-Checks werden
abgewiesen. Bereits laufende native Schritte können noch enden; Cleanup darf
deren bekannte Arbeit drainen und ausdrücklich checkpointen. Das ist kein
neuer Dispatch und kein erfolgreicher Reply für den unterbrochenen Request.
Es gibt keinen neuen normalen Abschlusslog nach einem Poisonfehler. Ein Reopen
ist ausdrücklich und liefert ggf. einen terminal unterbrochenen Receipt,
keinen automatischen Rerun. Belegtes Gameplay bleibt trotz Telemetrielücke
erhalten; sein Ledger-/Historynachweis bleibt getrennt vom unvollständigen Log.

A3.2 erhält direkte additive Broker-Hooks. Bestehende gepinnte Pi1.0.2-v1-Logs
werden über einen eigenen Adapter in denselben v2-Vertrag importiert. Der
historische Pi-Writer wird nicht umgeschrieben; eine spätere produktive
Live-v2-Übernahme braucht eine neue Pi-Sourceclosure und deren Qualifikation.
Der vorhandene HTTP-Observer bleibt explizit opt-in und ist kein nachträglich
behaupteter Hook im nativen CLI-Transport.

Die historischen Pi-Belege pinnen Node und 22 ausgewählte SDK-Dateien. Eine
später qualifizierte vollständige SDK-Installation wird ihnen nicht rückwirkend
zugeschrieben. Synthetische Reopen-Gegenfälle dieser Revision ergänzen die
vorhandenen tatsächlichen SIGKILL-Belege; sie wiederholen keinen vollständigen
nativen Prozessverlustlauf. Telemetriedateigröße und Laufzeitmehrkosten sind
hier nicht kapazitätsqualifiziert und benötigen vor einer Studie einen
eigenen Ressourcenbezug.

Dies ist ein abgegrenzter Komponentenabschluss, kein bereits auswählbarer
Studienlaufvertrag. `prepare.STORAGE_SOURCES` und die auswählbare
`learner_context.REVISION` werden hier nicht stillschweigend umdefiniert.
Vor produktiver Übernahme braucht es eine eigene erklärte Revision und eine
durchgängige Config-/Reservation-/Pre-Auth-/Start-/Freezeclosure der privaten
Writerquellen sowie der Telemetriespeicherung. Foundation-/Scoringintegration
bleibt eine eigene Revision mit neuem Freeze.

Die vorhandenen sechs Pi-v1-Requestabschlüsse enthalten keine Request-ID.
Ihr Import markiert `correlation_status=unavailable_in_source` und zählt
unkorrelierte Abschlüsse sowie Starts ohne zugeordnetes Ende. Die Reihenfolge
erfindet keine Paarung. Beobachtete Usage bleibt unabhängig davon erhalten;
direkte neue Abschlussereignisse ohne ID werden weiterhin abgewiesen.
