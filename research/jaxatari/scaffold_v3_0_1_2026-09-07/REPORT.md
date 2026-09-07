# Scaffold v3.0.1: parallele öffentliche Auswertungen

Branch `jaxatari-scaffold-v3.0.1`, Basis `jaxatari-scaffold-v3@3d6c1ba`.
Implementierung und Durchsatzmessung: `9f7e7fd`. Kein Learner gestartet,
keine bisherigen Runs oder Spielanbindungen geändert.

## Umfang

Eine zusätzliche Produktionsdatei `common/evaluations.py`: maximal zwei
Hintergrund-Episoden insgesamt, eigenständige Runtime-Zustände, gemeinsam
verwendeter kompilierter CPU-Kernel. Pro Episode ein neuer abgeschotteter
Policy-Prozess. SQLite bleibt ausschließlich beim Broker. Eine begrenzte,
bestätigte Übergabe öffentlicher Trace-Blöcke verhindert unbegrenztes Vorlaufen.

`submit_evaluation(path, seeds=..., max_decisions=..., workers=2)` kopiert und
hasht den eingereichten Quelltext. `result()`, `wait()`, `cancel()` und `release()`
verwalten den Auftrag. Zwei Kandidaten können parallel untersucht werden;
Ergebnisse sind nach angeforderten Seeds geordnet, mit Policy-Hash und
öffentlichen History-Referenzen. Es gibt keine automatische Policy-Auswahl.

Alle Worker teilen das bestehende Zeit-/Framebudget. Reservierungen erfolgen
atomar in höchstens 64 Entscheidungen großen Blöcken; ausgeführte Frames werden
separat gezählt, Fehler/Abbrüche behalten die Blockreservierung. Höchstens vier
aktive und 32 gespeicherte Aufträge. Der Supervisor beendet und verbindet die
Worker vor Freeze und Archivierung. Policy-Sensor, Manuals, Lernprompt und
finale Evaluation bleiben unverändert. Keine zusätzlichen Agents, kein Metal,
kein allgemeines Job-Framework und keine automatische Worker-Optimierung.

## Messung

M1-Host, vorhandene CPU-Installation. Synthetische Policy mit eigenem Zähler,
keine historische Spielpolicy. Pro Messung vier Entwicklungsseeds 0–3 mit
je 512 Entscheidungen. Reihenfolge: bisher synchron, neu ein Worker, neu zwei
Worker, neu zwei, neu einer, bisher synchron. Zwei Wiederholungen je Variante.
JIT-Aufwärmung separat. Zeit umfasst Policy-Prozessstart, Ausführung und
History-Aufzeichnung; nachträgliches Lesen/Hashen der Histories ist ausgeschlossen.

| Spiel | Bisher synchron | Neu: 1 Worker | Neu: 2 Worker | Durchsatz 2 Worker / bisher |
|---|---:|---:|---:|---:|
| Pong | 1,078 s | 1,019 s | 0,816 s | 1,32× |
| Frostbite | 3,233 s | 2,755 s | 2,959 s | 1,09× |

Bei Pong liefert Parallelisierung gegenüber dem neuen Einzelworker 1,25×
Durchsatz. Bei Frostbite ist sie gegenüber dem neuen Einzelworker hier rund
7 % langsamer (rund 7,4 % längere Laufzeit). Deshalb ist `workers=1` explizit
verfügbar. Keine universelle Beschleunigung oder Aussage über starke Policies:
kurzer Test mit einfachem Controller, keine langen natürlichen Episoden und
keine statistisch abgesicherte Leistungsstudie. Weitere Worker wurden nicht
untersucht. Asynchrones Weiterarbeiten ist auch bei einem Worker möglich.

Alle öffentlichen Übergänge einschließlich Aktionen, Rewards und Beobachtungen
stimmen zwischen den Varianten exakt überein. Insgesamt 98.432 native Frames,
49.216 pro Spiel; Budgetabrechnung entspricht den ausgeführten Frames.
4.200 Dateien der Runtime-Identität blieben unverändert. Kompakte Messdaten stehen auf dem Implementierungsbranch in
`research/jaxatari/scaffolds/revision_v3_0_1_checks/metrics.json`; vollständige lokale Histories bleiben ignoriert und komprimiert.

## Prüfungen und aufgetretene Fehler

- 52 vorhandene/neue Unittests: 47 bestanden, fünf vorhandene opt-in Tests
  übersprungen. Neue Prüfungen: Zustands-/Gedächtnisisolation, gleiche Histories,
  gemeinsame Budgetgrenze, parallele Kandidaten, Abbruch, Deadline,
  History-Quota, responsive Mailbox und unveränderlicher Policy-Hash.
- Der alte Supervisor-Testdummy hatte noch kein `close()`; an den neuen
  Lifecycle-Vertrag angepasst. Ein Testimport wurde korrekt im Mock-Kontext
  gehalten. Keine Änderung der Spielsemantik zur Behebung.
- Der erste native Versuch unter äußerer Sandbox scheiterte beim Start der
  isolierten Policy vor jedem Frame (0 Frames). Derselbe Code wurde außerhalb
  dieser äußeren Sandbox ausgeführt, mit unverändert aktiver innerer
  Policy-Sandbox; dieser zweite Versuch bestand.
- Kleine abschließende Korrektur: Schließen/Cancel verändert den Status bereits
  beendeter fehlgeschlagener Jobs nicht. Zehn betroffene Tests erneut bestanden;
  der gemessene Simulations-/Durchsatzpfad blieb unverändert.
- Vier frische Exporte enthalten weiterhin genau sieben öffentliche Dateien,
  leeres Memory und keine Policy. Kein neuer Modellaufruf.

Reservierung auf main: `27dc7a9`, maximal 120.000 Diagnoseframes auf absichtlich
wiederverwendeten öffentlichen Entwicklungsseeds. Kein finales Panel verbraucht.

## Grenzen

Client-Mailboxanfragen bleiben sequenziell. Lange alte synchrone evaluate/probe-
Aufrufe verzögern die Übernahme von Hintergrund-Histories; für überlappende
Auswertungen den neuen Submit-Zugang benutzen. Native Zustände und SQLite
werden nicht an Learner oder Policy übertragen. Parallel laufende Jobs können
bei knappem Restbudget abhängig von der Ausführungsreihenfolge scheitern;
vergleichbare Versuche müssen zusammen ins Budget passen.

Abbruch ist kooperativ; ein gerade laufender nativer Aufruf bzw. begrenzter
Policy-Aufruf muss zurückkehren. Kein Broker-Neustart nach Prozess-/Hostabbruch.
Keine zusätzlichen Diagnosewerkzeuge oder Änderungen des Methodenbriefings.

Workerzahl und gepufferte Daten sind begrenzt; es gibt keine harte gemeinsame
RSS-Grenze für Broker und alle Policy-Kindprozesse. Die bestehende Policy-RSS-
Prüfung erfolgt zwischen Anfragen und ersetzt kein gemeinsames Speicherlimit.

Gesicherter Abschlussstand: `c3175adb24a8c14735f7804d7ffbfb933db88634`.
