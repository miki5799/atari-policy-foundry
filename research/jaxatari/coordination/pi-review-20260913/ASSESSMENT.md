# Pi gegenüber OpenCode für unsere Forschungspipeline

Stand: 13. September 2026. **Pi ist ein vielversprechender Baustein für eine eigene
Harness, aber ein vollständiger Wechsel ist durch die vorhandene Evidenz nicht
begründet.** Der wichtigste erwartete Nutzen ist kontrollierbarere Integration.
Ein Vorteil bei Spielscore, Tokenverbrauch oder Zuverlässigkeit ist ungemessen.

Geprüft: veröffentlichter Release **v0.85.1**, Commit
`d981de1229ef899957bbe968bc8dcda02a21f477`, sowie Abgrenzung zum jüngeren main
`71dca871bc80b6bc97be37f0ca3189399d651fff`. Das frühere Repository badlogic/pi-mono
leitet zu earendil-works/pi um. Aktuelle Paketnamen verwenden `@earendil-works`.
Quellcode nur gelesen, nichts installiert, keine Pi-Modell- oder Spielaufrufe.
[Release](https://github.com/earendil-works/pi/releases/tag/v0.85.1),
[Quellidentitäten](source-review.json).

## Architektur und konkrete Bedeutung

Pi trennt Modellzugang (`pi-ai`), Agentenablauf (`pi-agent-core`) und die höhere
Coding-/Sitzungsschicht (`pi-coding-agent`). Der lokale SDK kann eingebettet
werden; OpenCodes dokumentierter SDK steuert dagegen einen Server. OpenCode
besitzt dabei ebenfalls Sitzungszugriff, Abbruch und Erweiterungen. Der Unterschied
ist der Ort und die Granularität der Kontrolle, nicht das bloße Vorhandensein von
Programmierschnittstellen.
[Pi SDK](https://github.com/earendil-works/pi/blob/v0.85.1/packages/coding-agent/docs/sdk.md),
[OpenCode SDK](https://opencode.ai/docs/sdk/).

| Unsere Anforderung | Potenzieller Nutzen von Pi | Grenze |
|---|---|---|
| Scaffold tief in den Agentenablauf einbetten | Eigene Tools und explizite Kontrolle an Modell-/Tool-/Turn-Grenzen | Forschungsregeln weiterhin selbst entwickeln |
| Vollständige Evidenz bei kleinem Modellkontext | Zustand und Modellansicht getrennt verwalten | Kürzere Ansichten können relevante Evidenz verlieren |
| Modelle/Tools/Komponenten ablatieren | Schlanker expliziter Aufbau ohne volle Coding-Oberfläche möglich | Schon andere Toolbeschreibungen verändern das Experiment |
| Unterbrechen und fortsetzen | Sitzungsformat und Lifecycle-Primitiven direkt nutzbar | Kein gemeinsamer Checkpoint unserer externen Prozesse |
| Weniger Brückencode | Vertrauenswürdige Pi-Tools könnten direkt unseren Broker ansprechen | Isolation und Framebuchhaltung dürfen nicht entfallen |

### 1. Einbettung statt Anpassung einer CLI

Der geprüfte Agentenkern hat `transformContext`, `convertToLlm`,
`beforeToolCall`, `afterToolCall`, `shouldStopAfterTurn` und `prepareNextTurn`.
Damit lässt sich unsere Steuerung explizit um einen Modell-/Toolzyklus legen.
`shouldStopAfterTurn` wird nach dem Modellturn und seinen Toolresultaten geprüft;
für harte Grenzen während eines laufenden Aufrufs bleiben Abbruchsignale und
Brokerkontrollen notwendig.
[Agentenkern](https://github.com/earendil-works/pi/blob/v0.85.1/packages/agent/src/agent.ts),
[Aufrufreihenfolge](https://github.com/earendil-works/pi/blob/v0.85.1/packages/agent/src/agent-loop.ts).

Für uns ist der erwartete Gewinn: Budgetsteuerung, Journalsichten und Abgabestatus
werden explizite Eingaben der Pipeline. Die frühzeitigen Abgaben von Terra/Luna
behebt das allein nicht. Eine geänderte Fortsetzungs- oder Abbruchregel wäre eine
eigene methodische Intervention und müsste separat getestet werden.

### 2. Kontext und Zustand getrennt halten

Pi dokumentiert Kontexttransformation vor Modellaufrufen, eigene Kompaktierung,
Toolresultat-Hooks und einen Hook nach der Provider-Serialisierung. Letzterer ist
für unsere Prüfung tatsächlicher Modellnamen, Effort-Einstellungen, Toolschemas
und Promptpräfixe interessant.
[Extensions](https://github.com/earendil-works/pi/blob/v0.85.1/packages/coding-agent/docs/extensions.md).

Sitzungen werden als JSONL-Baum gespeichert. Eigene Zustandseinträge müssen nicht
an das Modell gehen; eigene Nachrichten können gezielt in dessen Kontext eingehen.
Das passt zu einem vollständigen Forschungsjournal plus einer knappen aktuellen
Ansicht. Session-Forks können Entwicklungsvergleiche erleichtern; sie sind aber
keine unabhängigen Forschungsreplikate, wenn sie dieselbe Entdeckungsgeschichte erben.
[Sessionformat](https://github.com/earendil-works/pi/blob/v0.85.1/packages/coding-agent/docs/session-format.md).

Unser OpenCode-Scaffold kann bereits statische Instruktionen, persistierte Snapshots
an Toolresultaten und Kompaktierungshinweise. Die alten Cacheprobleme waren eine
Folge unserer dynamischen Systemprompt-Injektion, keine zwingende Eigenschaft von
OpenCode. Eine schlechte Pi-Kontexttransformation könnte denselben Fehler machen.
Pi ist hier eine möglicherweise klarere Umsetzung, kein nachgewiesener zusätzlicher
Cachegewinn. OpenCode erlaubt ebenfalls eigene Kompaktierungsprompts.
[OpenCode Plugins](https://opencode.ai/docs/plugins/),
[unser gemessener Kontextvergleich](../opencode-optimization-20260912/README.md).

### 3. Persistenz ist nicht gleich vollständiges Resume

Pi stellt Abbruch, Sitzungswiederaufnahme und einen fortsetzbaren Agentenkern bereit.
Das im Quellcode geprüfte `continue()` verlangt einen passenden Transkriptzustand;
eine letzte Assistant-Nachricht lässt sich ohne passende Fortsetzungsnachricht nicht
blind weiterführen. Ein abgebrochener Stream, dessen Toolaufrufe und bereits
verursachte Seiteneffekte müssen abgeglichen werden.

Unser Pausefehler lag in Supervisor und Broker: deren absolute Fristen liefen trotz
SIGSTOP weiter. Pi würde diese Fristen, native Frames, laufende Evaluationsjobs und
Evidenz nicht automatisch gemeinsam sichern. Dasselbe Problem muss bei beiden
Harnesses durch eine explizite Zustandsmaschine gelöst werden:

1. Neue Modell-/Toolarbeit sperren; aktive Arbeit kontrolliert beenden oder abbrechen.
2. Verursachte Frames und Toolergebnisse abschließend verbuchen.
3. Modelltranskript, Policyhashes, Journalposition, Foldzähler und Restbudget unter
   einer gemeinsamen Checkpoint-ID sichern.
4. Beim Resume alle Teile prüfen; Frist aus dem Restbudget neu bilden; alte Jobs
   nicht doppelt ausführen und die finale Evaluation nicht durch eine Pause auslösen.

Das ist ein vorgeschlagenes Design, keine vorhandene Pi-Garantie. Gesprächszustand
und API-seitig gelieferte Reasoning-Artefakte sind außerdem nicht der vollständige
interne Modellzustand.

## Kosten, Isolation und Reife

Pi dokumentiert ChatGPT-Plus/Pro-Anbindung über den Codex-OAuth-Provider. Im
Releasequellcode sind Sol/Terra/Luna im Modellgenerator und Changelog enthalten.
Unsere gewünschte Zugangsart ist damit grundsätzlich vorgesehen; sie wurde hier
nicht mit unserem Account getestet. Identische Modellnamen garantieren keine
identische Serialisierung, Cachebehandlung oder Abrechnung.
[Provider](https://github.com/earendil-works/pi/blob/v0.85.1/packages/coding-agent/docs/providers.md),
[Modelländerungen](https://github.com/earendil-works/pi/blob/v0.85.1/packages/ai/CHANGELOG.md).
Der Codex-Adapter hat eigene SSE/WebSocket-, Cache- und Reasoning-Behandlung.
[Transportquelle](https://github.com/earendil-works/pi/blob/v0.85.1/packages/ai/src/api/openai-codex-responses.ts).

Pi liefert keine eingebaute OS-Sicherheitsgrenze gegen Dateisystem-, Prozess-,
Netzwerk- oder Credentialzugriff. Unsere Broker-/Sandboxgrenzen bleiben erforderlich.
Insbesondere dürfen Extensions und Standardtools keinen Weg um die Kapsel herum
öffnen. Ein eigenes ResourceLoader-Konzept muss auch automatische Instruktions- und
Extension-Suche außerhalb des exportierten Arbeitsbereichs ausschließen.
[Projekt und Containerisierung](https://github.com/earendil-works/pi#permissions--containerization),
[SDK-Ressourcen](https://github.com/earendil-works/pi/blob/v0.85.1/packages/coding-agent/docs/sdk.md).

Minimalistische Produktphilosophie bedeutet nicht unveränderliche oder trivial kleine
Software. v0.85.1 behob unter anderem einen SDK-Paketierungsfehler aus v0.85.0;
main enthält weitere erhebliche Arbeit an einer experimentellen Harness-Schicht.
Für einen Versuch würde ich den veröffentlichten lokalen SDK pinnen und diese
experimentellen Interna zunächst vermeiden. Für unseren eigenen dünnen Loop ist
pi-agent-core später interessant, bringt aber mehr eigene Persistenz-/Betriebsarbeit.
[Releasehinweise](https://github.com/earendil-works/pi/releases/tag/v0.85.1).

## Empfehlung und nächster Vergleich

**Pi als zweiten Backend-Adapter erproben; OpenCode als Referenz behalten.**

Zunächst derselbe Broker, dieselben sieben freigegebenen Tools, dieselben
Instruktionen und dieselbe full/compact-Projektion. Pi-Standardtools deaktivieren;
nur unsere kontrollierten Werkzeuge registrieren. Direkte Brokeraufrufe zunächst
nur dann verwenden, wenn Sandbox- und Abrechnungssemantik unverändert nachgewiesen
werden; andernfalls die bestehende geprüfte Brücke weiterverwenden.

Vor Spielruns: synthetischer Toolablauf mit Requestprüfung, exakten Hashes und
Fehlerfällen; Pause/Resume nach einem Toolresultat sowie während eines Streams;
Crash zwischen Toolabschluss und Persistenz. Erwartete Invarianten: kein verlorenes
Restbudget, keine doppelte Frameabbuchung, kein erneuter Zugriff auf verbrauchte
Folds, keine Finaldaten im Lernkontext, kein falsches accepted-Signal.

Erst danach gepaarte, frisch reservierte Forschungsruns mit gleichem Modell/Effort,
aktivem Zeit-/Framebudget und Abgaberegeln. Zuerst nur die Harness wechseln.
Eine tiefer eingebettete Forschungsmethodik kommt als getrennte Intervention hinzu.
Messen: Implementierungsumfang, Fehler/Recovery, aktive Lernzeit, ungecachte Tokens,
Cacheanteil, Toolaufwand und natürliche finale Returns über mehrere unabhängige
Learner. Episoden allein ersetzen diese Replikation nicht.

Auf dieser Grundlage ist ein Vorteil bei Entwicklung und kontrollierten Ablationen
plausibel. Eine bessere Spielpolicy ist eine offene empirische Frage. Bestehende
OpenCode-Ergebnisse liefern keinen kausalen Nachweis für oder gegen Pi.
