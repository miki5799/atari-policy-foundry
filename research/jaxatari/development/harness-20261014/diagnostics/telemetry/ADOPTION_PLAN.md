# Enger Adoptionsplan für die gemeinsame Foundation

Dies ist ein nach dem Komponentenabschluss verfasster Integrationsplan,
keine bereits ausgeführte Adoption. Ausgangspunkte sind die gelesene Foundation
`1d7cc0a` und Telemetriequelle `bb9074e`; ein späterer Integrator prüft zuerst
deren dann tatsächlich ausgewählte Nachfolger und hält alle bisher erklärten
18 Composition-Felder fest. O17-CLIabschluss/-Resume und Scoring werden nicht
durch Telemetrie umdefiniert. Es bleiben ausschließlich lokale Fake-/Loopback-
Qualifikationen zulässig, bis der Nutzer ausdrücklich anders entscheidet.

1. **Eigene Kompositionsrevision erklären.** Die ausgewählten fünf privaten
   Runtimeänderungen (`telemetry.py`, `transport_observer.py`, Broker,
   Evaluations und Supervisor) gezielt auf eine neue Foundationrevision
   übertragen. Die bestehende Revision nicht umetikettieren. API, Folds,
   Episode-/Scoringvertrag und Budgetabrechnung aus der Foundation erhalten;
   Konflikte einzeln prüfen. Telemetrie ist keine neue öffentliche Toolfläche.

2. **Telemetrie als eigenständige Ressource einfrieren.** Ein eigener
   `telemetry_revision`-/`telemetry_contract`-/Hash-/Sourceclosure-Satz benennt
   mindestens maximale codierte Eventbytes, Event-/Streamzahl pro Run,
   maximale lebende Datei-/Verzeichnisbytes und Archiv-/Fehlerreserve. Die
   konkrete Profilgröße folgt einem lokalen Größenbeleg mit maximal zulässigen
   Metadaten und der gewählten100K-/1M-Runfamilie; sie wird vor Export numerisch
   eingefroren. Sie darf unabhängig vom Framebudget vorzeitig binden. Auch
   Nullframe-Status-, Reset-, Fehler- und Reopenabläufe zählen. Kein Eviction,
   stilles Sampling, Abschneiden, Budgetreset beim Resume oder Frame-Refund.

3. **Vor Wirkungen Logkapazität zulassen.** Codierte Worst-Case-Eventgröße ohne
   Kompressionsannahme begrenzen. Ein Dispatch oder Async-Arbeitschunk darf
   erst beginnen, wenn seine begrenzte Folge an notwendigen Metadaten in der
   Telemetriequote Platz hat; bei Erweiterungen und Retries erneut zulassen.
   Berechnungen für parallele Producer unter einer gemeinsamen Runreserve
   halten. Quotenende vor Wirkung verbraucht weder Fold noch Frames. Ein
   unerwarteter Schreibfehler nach Wirkung bleibt fatal/poisoned und bewahrt
   beobachtete Charge/History; der fehlende Logeintrag wird keine verlorene
   Wirkung. Der genaue Reservierungsmechanismus bleibt der Implementierung
   überlassen; seine konservative Obergrenze muss ausführbar belegt sein.

4. **Diskadmission addieren.** Aktuelle Foundation-DBadmission bindet DB,
   Checkpoint und Responseheadroom, noch keine Telemetriedateien. Vor Auth,
   Allokation, Workerstart und relevanter Dateierweiterung Telemetriequote,
   höchste temporäre Archivdoppelung, sichere Abschluss-/Fehlerreserve und
   übrige erklärte Runressourcen gemeinsam prüfen. Für parallele Runs
   konkurrierende Zusagen ausdrücklich koordinieren; eine momentane
   `disk_usage.free`-Probe ist keine exklusive Plattenreservierung. Native
   CLI-/SDK-Sessions, stderr und andere private Logs bleiben eigene Ressourcen;
   sie dürfen nicht stillschweigend in einer Telemetrie-DBquote verschwinden.

5. **Identität vor Allokation binden.** Die privaten Writer-/Observerquellen
   in `prepare.STORAGE_SOURCES` oder eine gleichwertige eigene geprüfte Closure
   aufnehmen. Neuer Vertrag und Hash müssen bytegleich durch Config,
   Registry-/Reservation, Exporter, Pre-Auth, Start, Resume und Freeze gehen.
   Änderung von Quote, Dateien, CLI-/SDK-/Katalogpin oder Clock-/Usagebedeutung
   nach Export wird vor Reservierung/Auth/Modellrequest abgewiesen. Die sechs
   öffentlichen Kapseldateien erhalten keine privaten Telemetrieinhalte.

6. **Pi-Live-v2 separat adoptieren.** Den aktuellen gepinnten Pi-Adapter
   gezielt auf v2 übernehmen und neu schließen/qualifizieren. Aktive SDK-
   Request-ID auch am Abschlusscallback führen; bei unbekannter Zuordnung
   weiterhin unbekannt ausgeben. SDK-Call bleibt getrennt von HTTPversuchen,
   Pi-`uncached_input_tokens` bleibt von inklusivem `input_tokens` ausdrücklich
   unterscheidbar; unbekannte inklusive Werte werden nicht abgeleitet.
   Jede Prozessuhr bekommt eine stabile Prozess-/Streamidentität. Lokaler
   Fakeprovider prüft Erfolg, Retry-/Compactioncallback, Toolfehler, Abort und
   fehlende Abschlussdaten; kein realer Provider-/Cacheleistungsclaim.

7. **Die entscheidenden Gegenfälle gemeinsam qualifizieren.** Quotenende vor
   Dispatch/Foldclaim; echter lokaler Schreib-/ENOSPCfehler vor und nach
   Settlement/Replycommit; parallele Chunkadmission; Nullframe-Requestflut;
   Reopen ohne Quoten-/Sequenzreset; Archive mit Doppelbelegung und Fehler;
   Source-/Quota-/Clockdrift vor Allokation; Telemetrielücke mit dennoch
   vorhandener Ledgerwirkung. Bestehende erfolgreiche Komponentenfälle gezielt
   übernehmen. Eine neue tatsächlich kombinierte Loopback-CLI-/Brokerpause
   braucht einen eigenen Sourcefreeze; Einzelbelege werden nicht additiv als
   vollständige Recovery ausgegeben.

Abnahme dieser Folgerevision bedeutet: ein auswählbarer ausdrücklich neuer
Runvertrag, unabhängige konservative Telemetrieadmission, identische Pins an
allen Übergängen und lokale Gegenfälle mit erhaltenen Failure-/Usage- und
Budgetbelegen. Reale Inferenz, zusätzliche Spielframes und wissenschaftliche
Vergleiche bleiben davon getrennte Nutzer-/Budgetentscheidungen. Das Profil
verspricht keine vollständige Ausnutzung des Framebudgets bei beliebig vielen
Nullframeaufrufen oder beliebigen Payloads.
