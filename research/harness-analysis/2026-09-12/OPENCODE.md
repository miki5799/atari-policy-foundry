# OpenCode als Forschungs-Harness: Quellcodeanalyse

Stand: 12. September 2026. Reine Quellenanalyse; keine Installation, Anmeldung, Modellabfrage, Spielevaluation oder Änderung bestehender Agentenumgebungen.

## Identität und belastbare Reichweite

Untersucht wurde **anomalyco/opencode v1.18.30**, Commit **3104c1428ec91f809e5ab86631300de41eb6952e**, Commit-Zeit **2026-09-09T03:34:14Z**. GitHubs `releases/latest` löste beim Abruf auf diesen stabilen Release auf. Die Veröffentlichung nennt unter anderem einen neuen GPT-6-Astra-Systemprompt und Aktualisierungen des OpenAI- und Azure-SDK. Gemeint ist das aktuelle TypeScript-Projekt unter `anomalyco/opencode`, nicht ein anderes oder historisches Repository gleichen Namens. Der Quellcode steht unter MIT-Lizenz. [Release](https://github.com/anomalyco/opencode/releases/tag/v1.18.30), [Lizenz](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/LICENSE#L1-L21).

Lokaler, auf diesen Commit fixierter Quellcache: `.local/jaxatari/harness-analysis/opencode-latest`. Der zunächst geklonte Default-Branch wurde ausdrücklich durch einen Checkout des Releases ersetzt. Die nachstehenden Aussagen beziehen sich auf diesen Release, nicht auf bewegliche Online-Dokumentation. Quellpfade in Links sind dauerhaft an den vollständigen SHA gebunden.

**Urteil:** OpenCode ist eine plausible Plattform für eine eigene, eng definierte Forschungs-Harness. Der größte unmittelbare Nutzen liegt in expliziten Tool-Schemata, austauschbaren Agentenprompts, Compaction-Hooks und einem headless steuerbaren Lauf. Die gefährlichste Fehlannahme wäre, seine Berechtigungen als Ersatz für unsere bisherige Betriebssystemisolation anzusehen. Ein Wechsel ist außerdem kein neutraler Transportwechsel: Default-Prompts, Tooldarstellung, Bildbehandlung, Kontextreduktion und Provideradapter verändern die Lernbedingungen.

Die Analyse verfolgt die tatsächlich aufgerufenen Pfade des Release-Codes. Sie ist keine vollständige Sicherheitsprüfung, Laufzeitverifikation oder empirische Leistungsbewertung. Wo Folgerungen oder Entwürfe über den Code hinausgehen, werden sie als solche behandelt.

## 1. Agentenschleife und Promptaufbau

Die zentrale Schleife lädt den nach Compaction gefilterten Nachrichtenverlauf aus dem Session-Speicher, ermittelt letzte User-/Assistant-Nachrichten, bearbeitet Subtasks und Compaction-Ereignisse und ruft dann erneut den Prozessor auf. Ein finales Finish ohne ausstehende lokale Tools beendet die Schleife. Auch wenn ein Provider `stop` mit Toolaufrufen liefert, läuft sie weiter, damit Ergebnisse zurück ans Modell gelangen. Der Prozessor unterscheidet Toolzustände und fehlerhaft abgebrochene verwaiste Aufrufe. [Loop](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/prompt.ts#L1081-L1179).

Ein Agent kann Modell, Prompt, Parameter, Berechtigungen und `steps` definieren. **`steps` ist im geprüften Schleifenpfad kein belastbares Ressourcenlimit:** Beim Erreichen wird ein `MAX_STEPS_PROMPT` an die Modellnachrichten angehängt; die vorhandenen Tools werden an diesem Punkt weitergereicht. Ein externer Supervisor muss daher weiterhin Uhrzeit, Interaktionsframes, Modellaufrufe und gegebenenfalls Tokens begrenzen. [Schrittbehandlung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/prompt.ts#L1178-L1183), [Prozessoraufruf](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/prompt.ts#L1270-L1286).

Der Modellinput entsteht aus mehreren Ebenen:

1. Agentenprompt, falls vorhanden; andernfalls ein modellabhängiger eingebauter Prompt.
2. Umgebungsangaben, geladene Projekt-/globale Instruktionen, MCP-Instruktionen und verfügbare Skills.
3. Optionales Systemfeld der User-Nachricht.
4. Plugin-Transformation des Systems und des Nachrichtenverlaufs.
5. Provider- und SDK-spezifische Transformationen der Nachrichten, Tools und Parameter.

GPT-6 erhält im Release einen eigenen Astra-Prompt, GPT-Modelle mit `codex` im Modellnamen einen anderen Codex-Prompt, andere GPT-Modelle einen allgemeinen GPT-Prompt. Das ist keine automatische Übernahme der Systeminstruktionen unserer Codex-CLI-Version. Ein eigener `agent.prompt` ersetzt den modellabhängigen Grundprompt; die übrigen Systemanteile bleiben ohne weitere Konfiguration/Hook bestehen. [Promptauswahl](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/system.ts#L28-L50), [Zusammensetzung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/llm/request.ts#L56-L112), [Umgebung/Skills/MCP](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/prompt.ts#L1252-L1269).

Für unsere unabhängigen Entdeckungen ist die automatische Instruktionssuche besonders relevant: globales `AGENTS.md`, gegebenenfalls `~/.claude/CLAUDE.md`, Projektdateien `AGENTS.md`, `CLAUDE.md`, historisches `CONTEXT.md`, explizite lokale und sogar URL-Instruktionen können hineingelangen. Beim Lesen tieferer Dateien werden weitere lokale Instruktionen ergänzt. **Eine neue Session allein ergibt also keine saubere Kapsel.** Wir benötigen isolierte Konfigurations-/Datenverzeichnisse, ausschließlich freigegebene Instruktionen, explizit deaktivierte fremde Skills/Plugins und ein Archiv des tatsächlich zusammengesetzten Modellinputs. [Instruktionssuche](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/instruction.ts#L60-L168), [dateinahe Ergänzungen](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/instruction.ts#L179-L220).

## 2. Provideradapter und ChatGPT-Abonnement

Der normale Lauf nutzt die AI-SDK-Integration. Ein nativer `@opencode-ai/llm`-Pfad ist experimentell und optional; bei nicht unterstützten Fällen fällt er begründet auf AI SDK zurück. Diese Entscheidung wird geloggt. Für einen kontrollierten Vergleich sollte dieser alternative Pfad zunächst deaktiviert bleiben. [Runtimeauswahl](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/llm.ts#L224-L268).

OpenCode bringt ein **internes OpenAI-Codex-Authentifizierungsplugin** mit. Es bietet Browser- und headless OAuth-Verfahren für ChatGPT Plus/Pro an. Bei OAuth verwaltet es Tokenrefresh, fügt den Bearer-Token und gegebenenfalls die Account-ID hinzu und leitet Responses-Aufrufe an `https://chatgpt.com/backend-api/codex/responses` um. Das ist im Code vorhanden, keine bloße Community-Erweiterung. Die OpenCode-Dokumentation beschreibt den Plus/Pro-Login ebenfalls. [Internes Plugin](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/plugin/index.ts#L62-L85), [Refresh und Routing](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/plugin/openai/codex.ts#L328-L435), [Loginmethoden](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/plugin/openai/codex.ts#L439-L550), [Providerdokumentation](https://opencode.ai/docs/providers/#openai).

Drei Dinge sind zu trennen:

- **Technische Unterstützung:** durch OpenCodes Code und Dokumentation belegt.
- **Offizielles OpenAI-Zugangsmodell:** Die geprüfte OpenAI-Dokumentation unterscheidet ChatGPT-Abonnementzugang und API-Zugang mit verbrauchsbezogener Abrechnung für Codex-Clients. Sie belegt hier keine allgemeine, dauerhafte Zusage für beliebige selbstgebaute direkte Backend-Clients. Das ist eine offene Portabilitätsfrage, kein aus dieser Analyse abgeleitetes Verbot. [OpenAI Authentifizierung](https://learn.chatgpt.com/docs/auth).
- **Ökonomie und Verfügbarkeit:** Der Code kann weder künftige Quoten noch Modellzugang, Fair-use-Grenzen, Vertragsbedingungen oder Routingkonstanz garantieren. Ein funktionierender Login darf daher nicht mit uneingeschränkt kostenfreiem Compute gleichgesetzt werden.

Bemerkenswert für den Vergleich: Das OAuth-Plugin setzt die Modellpreise auf null, filtert unterstützte Modelle und setzt für GPT-5.5-/GPT-5.6-Namen Limits auf 400.000 Kontext-, 272.000 Input- und 128.000 Output-Tokens. Die Anzeige von null Kosten ist eine Abbildung der Abonnementnutzung, keine Messung tatsächlich kostenloser oder unbegrenzter Arbeit. Ein exakt benanntes Modell muss vor einem späteren Experiment auf Verfügbarkeit und wirksame Parameter geprüft werden; die reine Existenz einer frei konfigurierbaren Modell-ID beweist die Backendverfügbarkeit nicht. [OAuth-Modelltransformation](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/plugin/openai/codex.ts#L288-L325).

Bei OpenAI OAuth wird das zusammengesetzte System als `instructions`-Provideroption übergeben; bei gewöhnlichen Providern werden Systemnachrichten davor gestellt. Optionen werden in der Reihenfolge Providerdefaults → Modelloptionen → Agentoptionen → gewählte Variante vereinigt und danach von `chat.params` verändert. Auch dieses Verhalten muss beim Abgleich mit Codex erfasst werden. [Requestvorbereitung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/llm/request.ts#L80-L132).

WebSockets sind in stabilen Releases ausdrücklich optional; prerelease/local/dev/beta verwenden sie standardmäßig. Der Pool hält Sessionsockets, fällt bei Fehlern auf HTTP zurück und nutzt noch keine `previous_response_id`-Fortsetzung. Das beeinflusst Latenz und Fehlermuster, ohne die Forschungshypothese zu ändern. Transportwahl deshalb fixieren. [Defaultschaltung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/plugin/index.ts#L62-L73), [Transportdesign](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/plugin/openai/README.md#L1-L31).

## 3. Tools, MCP und tiefe Integration unserer Scaffolds

OpenCode registriert eingebaute Tools, projektlokale JS/TS-Tools und Plugin-Tools. Plugin-Tools erhalten ein explizites Schema, Session-/Call-ID, Abbruchsignal und Metadatenkontext. Sie können strukturierte öffentliche Resultate sowie Anhänge zurückgeben. Vor und nach Toolausführung liegen Hooks. MCP-Tools und Ressourcen erhalten entsprechende Modelleingaben und Berechtigungsprüfungen. Für OpenAI-Responses-kompatible Funktionen setzt die Requestvorbereitung `strict: false`; **ein JSON-Schema ersetzt die vertrauenswürdige serverseitige Validierung nicht**. [Pluginregistrierung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/registry.ts#L125-L195), [Toolwrapper](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/tools.ts#L59-L133), [Schemas](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/llm/request.ts#L148-L158).

Für GPT werden standardmäßig `apply_patch` und nicht die getrennten Edit/Write-Werkzeuge angeboten. Schon die Werkzeugauswahl hängt damit vom Modellnamen ab. Ein experimenteller Code-Mode kann MCP-Aufrufe in einem begrenzten Interpreter orchestrieren. Das könnte später Batch-Experimente und selektive Auswertung erleichtern; der aktuelle Code-Mode ist kein Ersatz für unsere OS-Isolation. Zunächst abschalten, später als eigene Variation prüfen. [Toolfilter und Code-Mode](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/registry.ts#L280-L308), [Orchestrierung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/code-mode.ts#L199-L274).

**Empfohlene Integration:** Der bisherige öffentliche Broker bleibt die Autorität für zulässige Beobachtungen, native Frames, Entwicklungsfolds und Historien. Zuerst bleibt sogar der Shell→Python→Mailbox-Weg unverändert. Ein späteres Tool `experiment` oder `history_query` ist lediglich ein schmaler Adapter auf dieselbe öffentliche Broker-API. Der private Evaluator, Final-Seeds, Source-Implementierung und Freeze-Entscheidungen bleiben außerhalb des Agentenprozesses und seines lesbaren Verzeichnisses.

Das löst ein konkretes Problem unserer bisherigen Konstruktion: Syntax, Dateiübergaben und Serialisierung lassen sich vor der Spielausführung prüfen, ohne dass das Modell dieselben Aufrufdetails laufend per Shell neu zusammensetzt. Es löst aber nicht automatisch die Qualität einer Hypothese oder einer Labyrinthrepräsentation. Ein weniger fehleranfälliger Toolweg kann dennoch die beobachtete wissenschaftliche Leistung verändern, weil mehr des Zeitbudgets für valide Experimente übrig bleibt.

## 4. Berechtigungen sind keine Isolation

OpenCodes eigenes Sicherheitsdokument sagt ausdrücklich, dass es den Agenten **nicht sandboxed** und dass das Permission-System keine Sicherheitsisolation bereitstellt. Defaults erlauben viele Operationen; spezifische Situationen wie externe Verzeichnisse und wiederholte identische Aufrufe können Rückfragen erzeugen. [Sicherheitsmodell](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/SECURITY.md#L13-L20), [Agentdefaults](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/agent/agent.ts#L119-L155).

Projektlokale Tooldateien werden dynamisch importiert; Plugin-Toolcode wird direkt im Hostprozess ausgeführt. Eine vom Learner veränderbare Tooldatei wäre deshalb die falsche Erweiterungsstelle: Nach einem Reload könnte Agentencode mit Harnessrechten laufen. Unsere Adapter und Konfiguration müssen vertrauenswürdig, vor dem Lauf fixiert und für das Modell unveränderbar sein. Der Codebefund begründet diese Anforderung unmittelbar. [Import/Ausführung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/registry.ts#L143-L195).

Für die Migration bedeutet das:

- Modelltransport/Auth laufen in einem vertrauenswürdigen Harnessprozess mit minimalem Providerzugang.
- Shell, Python und Policy-Ausführung behalten das geprüfte macOS-Profil beziehungsweise eine äquivalente externe Isolation.
- Toolprozesse bekommen eine explizite erlaubte Umgebung; Zugangsdaten, Authdateien und allgemeine Hostzugriffe werden nicht mitgereicht.
- Direkte Read-/Search-/File-/MCP-Tools werden ebenfalls beschränkt oder durch Adapter ersetzt. Nur die Shell zu isolieren reicht nicht, wenn ein alternatives natives Read-Tool private Quellen lesen kann.
- Die Abnahme prüft tatsächliche Nichtlesbarkeit privater Quellen und tatsächlichen Netzzugriff, nicht nur Konfigurationswerte.

Diese Punkte erhalten die vorhandene Versuchsgültigkeit. Sie sind kein vorgeschlagener Umbau des Evaluators in OpenCode.

## 5. Kontext, Beobachtungsverluste und Gedächtnis

Die neueste Version hat mehrere unabhängige Verluststellen:

| Stufe | Geprüftes Verhalten | Bedeutung für uns |
|---|---|---|
| Toolausgabe | Standardmäßig höchstens 2.000 Zeilen oder 50 KiB; Volltext separat gespeichert | Ein erfolgreicher Toolaufruf kann dem Modell nur einen Ausschnitt zeigen. |
| Volltextablage | Cleanup nach sieben Tagen | Keine dauerhafte Forschungsarchivierung. |
| Optionales Pruning | Standard **aus**; falls an: ältere Ergebnisse jenseits 40.000 geschützter Tooloutput-Tokens werden bei mindestens 20.000 eingesparten Tokens als kompakt markiert; Skill-Tool geschützt | Kontrollieren, welche Evidenz später noch im Prompt auftaucht. |
| Automatische Compaction | Standard **an**; Grenze aus Modellinputlimit und Reserve abgeleitet | Modellkatalog und Outputlimit beeinflussen Zeitpunkt. |
| Compaction-Serialisierung | Ältere Toolresultate werden auf maximal 2.000 Zeichen pro Ergebnis begrenzt | Der Zusammenfasser kann eine entscheidende Beobachtung nie sehen. |
| Jüngster unveränderter Verlauf | Standardbudget bis 15.000 Tokens, an Kontextgröße gekoppelt; konfigurierbar | Nicht der gesamte letzte Forschungszyklus bleibt notwendigerweise erhalten. |

[Toolkürzung und Retention](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/truncate.ts#L12-L81), [Konfigurationsdefaults](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/core/src/v1/config/config.ts#L136-L166), [Pruning](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/compaction.ts#L271-L317), [Serialisierung/Tailbudget](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/compaction.ts#L28-L119), [Overflow](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/overflow.ts#L8-L33).

Compaction läuft als eigener Agent ohne Tools, mit entweder dessen konfiguriertem Modell oder dem bisherigen Usermodell. Der Hook `experimental.session.compacting` kann zusätzlichen Kontext liefern oder den Zusammenfassungsprompt ersetzen. Damit lässt sich der Forschungsstand gezielt erhalten: Hypothese, Vorhersage, Experiment-ID, exakter Policyhash, Unsicherheit, Ergebnis, offener Gegenversuch, verbleibendes Budget. **Ein automatisch formulierter Summarytext darf dennoch nicht das Evidence-Ledger ersetzen.** Idealerweise schreibt der Broker ein maschinenlesbares öffentliches Zustandsobjekt; die Harness stellt eine geprüfte Projektion bereit. [Compactionausführung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/compaction.ts#L358-L445).

Auch Bilder sind kein unveränderlicher Durchleitungskanal: Toolanhänge werden normalisiert; misslungene Größenreduktion kann Bilder auslassen und einen Texthinweis ergänzen. Für RGB-Vergleiche muss die tatsächlich versendete Bildidentität separat erfasst werden. [Bildbehandlung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/processor.ts#L390-L411).

## 6. Hooks: viel möglich ohne Fork, aber kein beliebiger Scheduler

Die bestehende Pluginoberfläche enthält Events, Config, Tooldefinitionen, Auth/Provider, Chatnachrichten, Parameter/Headers, Tool-before/-after, Shellumgebung, System-/Nachrichtentransformation und Compaction-Eingriffe. Mehrere für die Forschung besonders interessante Hooks heißen ausdrücklich `experimental`; Versionsfixierung und Adaptertests gehören deshalb zum Laufvertrag. [Hookvertrag](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/plugin/src/index.ts#L222-L308).

| Ziel | Geeignete Ebene | Einschränkung |
|---|---|---|
| Ein Agent mit Forschungsinstruktionen, festem Modell/Reasoning | Konfiguration | Tatsächlich zusammengesetzten Prompt archivieren. |
| Natives öffentliches Experiment-/History-Tool | Gepinntes Plugin oder MCP-Adapter | Keine privaten Daten/Evaluatorfunktionen freigeben. |
| Kompakte Ergebnisprojektion und Evidenzverweise | Tool-after bzw. Toolimplementierung | Vollbelege unverändert extern erhalten. |
| Forschungszustand nach Compaction erhalten | Compaction-Hook + externer Zustand | Experimenteller Hook; Summaryverlust messen. |
| Laufüberwachung, Abbruch, Archivierung | Headless SDK/Server + externer Supervisor | Native Spielbudgets weiter brokerseitig. |
| Exakt identische Codex-Transport-/Kontextsemantik | Wahrscheinlich Patch/Fork oder eigener Loop | Nicht allein per Agentenprompt reproduzierbar. |
| Deterministisch erzwungene Phasenfolge, Hardbudgets über sämtliche Modellaufrufe | Externer Controller, bei tieferem Eingriff kleiner Fork/eigene Schleife | Kein bloßes `steps`-Setting. |
| Allgemeine Host-/Netzisolation | Externer OS-Mechanismus | OpenCode-Permissions genügen nicht. |

Ein großer früher Fork würde schnell Transport-, Provider-, Datenbank- und Pluginmigrationen zum eigenen Wartungsproblem machen. Besser ist ein kleines versioniertes Forschungsplugin hinter einem stabilen eigenen `HarnessAdapter`. Erst wenn eine konkrete, gemessene Grenze der Hooks verbleibt, eine kleine Patchserie führen.

## 7. Headless-Betrieb, Persistenz, Retry und Budgetmessung

Der Server bietet Sessionmessages, Fork, Abbruch, Zusammenfassung, synchrone und asynchrone Prompts; dazu ein generiertes JavaScript-SDK/OpenAPI-Schema. Dadurch kann unser Supervisor eine Session erzeugen, Events konsumieren, den Lauf kontrollieren und bei Ende Artefakte abholen, ohne ein Terminalinterface fernzusteuern. [Sessionhandler](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts#L206-L326), [SDK](https://github.com/anomalyco/opencode/tree/3104c1428ec91f809e5ab86631300de41eb6952e/packages/sdk/js/src/v2).

Die Persistenz verwendet SQLite mit WAL und Fremdschlüsselprüfung. Das ist nützlich für Wiederaufnahme und Inspektion, aber kein automatischer Beweis einer vollständig rekonstruierbaren externen Experimenttransaktion. Der SSE-Handler registriert einen Listener mit In-Memory-Queue, schickt Live-Events und Heartbeats; er zeigt hier keine garantierte historische Wiederholung verpasster Events. Eventstream daher mit persistenten Sessionmessages und eigenem append-only Laufledger abgleichen. [Datenbank](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/core/src/database/database.ts#L22-L54), [SSE](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/server/routes/instance/httpapi/handlers/event.ts#L25-L85).

Die Retrykomponente definiert fünf Retries, exponentielles Backoff ab zwei Sekunden, Jitter und Beachtung von Retry-After-Headern; Kontextoverflow wird nicht wie ein gewöhnlicher transienter Providerfehler behandelt. Tools haben persistierte Pending-/Running-/Completed-/Error-Zustände und Abbruchsignale. Daraus folgt **keine Exactly-once-Garantie** für externe Spieleinteraktionen. Ein unterbrochener Aufruf kann bereits Frames verbraucht haben. Unsere Brokertransaktion benötigt weiter eine eindeutige Experiment-ID, bestätigte Reservierung/Verbrauch und wiederholbar abfragbaren Terminalstatus. [Retries](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/retry.ts#L26-L98), [Toolzustände](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/processor.ts#L220-L251).

Tokenstatistik normalisiert Input getrennt von Cache-Lese/-Schreibanteilen sowie Output getrennt von Reasoning. Beim Vergleich mit unseren Codex-Zahlen müssen diese Definitionen angeglichen werden: OpenCode `input` ist in diesem Pfad **nicht** der gesamte inklusive gecachter Tokens gelesene Input. Für einen Totalvergleich sind Cacheanteile hinzuzurechnen; beim Output muss geprüft werden, ob Reasoning bereits enthalten ist. Kostenberechnung ist Katalogpreisrechnung und bei OAuth durch Nullpreise entkoppelt. [Usage-Normalisierung](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/session.ts#L342-L403).

Zusätzliche Modellarbeit ist zu beachten: Die erste Schleifenrunde startet gegebenenfalls Hintergrund-Titelgenerierung; Compaction kann einen weiteren Modellaufruf erzeugen, Subagents weitere Sessions. Ein vorab gesetzter Sessiontitel verhindert im geprüften Titelpfad die Defaulttitelgenerierung. Messen sollten wir alle zugeordneten Requests, nicht nur die sichtbaren Agentenantworten. [Titelguard](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/prompt.ts#L193-L235), [Titelstart](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/session/prompt.ts#L1132-L1139).

## 8. Subagents und Unabhängigkeit

`task` startet eine Kindsession mit explizitem Prompt und optionaler Wiederaufnahme einer vorhandenen Task-ID. Modell/Variante können geerbt oder vom Agenten überschrieben werden. Die maximale Verschachtelung ist standardmäßig eins. Background-Subagents sind experimentell und benötigen ein Flag; Resultate können danach als synthetische Nachricht an den Parent gelangen. Das ist brauchbare parallele Arbeit, aber **keine automatische unabhängige Forschungsentdeckung**. Geteiltes Arbeitsverzeichnis, globale Instruktionen, Tools und vom Parent formulierte Prompts können Wissen übertragen. Für unabhängige Replikate weiterhin getrennte Kapseln/Run-IDs und nur freigegebene Eingaben verwenden. [Taskaufbau und Tiefe](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/task.ts#L92-L184), [Prompt und Resultat](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/packages/opencode/src/tool/task.ts#L197-L240).

## 9. Konkrete Umsetzung und kritische Bewertung

Die These, dass tiefere Integration bessere Ergebnisse **ermöglichen kann**, ist gut begründet. Die stärkere These, dass sie bessere Ergebnisse **liefern muss**, ist durch Architekturargumente nicht gedeckt. Sie kann mehr gültige Versuche pro Minute erlauben, aber ebenso Exploration einengen, falsche Zustandsabstraktionen verfestigen oder durch umfangreiche Hooks einen schwerer verständlichen Regelapparat schaffen.

Auch die gedachte Trennung „methodischer Fehler müsste beide Harnesses betreffen; Infrastrukturfehler nur eine“ ist zu stark. Methoden und Infrastruktur interagieren: Eine Dokumentationspflicht kann unter großer Kontextlänge tragbar sein und nach aggressiver Compaction scheitern. Eine richtige Hypothese kann wegen eines gekürzten Tooloutputs verworfen werden. Eine fragile Schnittstelle kann die verfügbare Zeit so verändern, dass ein Planer nie ausgereift wird. Gleichartige schlechte Scores identifizieren daher keine gemeinsame Ursache; unterschiedliche Scores identifizieren keinen reinen Infrastrukturfehler.

Vorgeschlagene Reihenfolge:

1. **Null-Spiel-Abnahme:** einen aufgezeichneten oder synthetischen Broker mit identischen öffentlichen Antworten hinter Codex und OpenCode anschließen. Saubere Startinputs, funktionierende Werkzeug-/Fehlerformate, Timeout/Abbruch, Restart, keine doppelten Transaktionen, Hardbudgets, private Source-Denial, Netzzugriff und vollständige Usagezuordnung prüfen.
2. **Angleichungsarm:** OpenCode v1.18.30, ein eigener Agent, identisches erreichbares Modell/Reasoning, gleicher Scaffoldprompt, gleiche externe Isolation, gleicher Shell/CLI-Weg, keine zusätzlichen Tools/Subagents/experimentellen Transportschalter. Verbleibende unvermeidbare Unterschiede als Harness-Treatment dokumentieren.
3. **Eine Infrastrukturänderung:** denselben Broker über native schemaspezifische Tools anbieten. Zunächst keine neue Forschungsstrategie oder zusätzliche Beobachtungsinformation. Messen: Aufruffehler, Reparaturrunden, Wandzeit bis gültigem Ergebnis, Anteil gültiger Experimentzeit, tatsächlich gesendete Observationbytes/-tokens, Wiederholungsverbrauch.
4. **Eine Gedächtnisänderung:** maschinenlesbare öffentliche Evidenzübersicht plus getestete Compaction-Projektion. Messen: verlorene Fakten/IDs, falsche Wiederholungen, inkonsistente Hypothesen, Qualität unter künstlich ausgelöster Kontextreduktion.
5. **Erst danach methodische Phasensteuerung:** explizite Hypothesen-/Vorhersage-/Experiment-/Analyse-/Freeze-Zustände oder spezialisierte Subagents. Durchsetzung und zusätzliche Modellcalls als eigenes Treatment zählen.
6. **Empirische Entscheidung:** mehrere unabhängige Entdeckungen pro Arm, neue reservierte Finalpanels, gleicher externer Evaluator. Harness × Methodik möglichst gekreuzt statt nur zwei große Gesamtpakete vergleichen. Leistungskennzahlen durch erfolgreiche experimentelle Zyklen, Fehlerarten und Compute ergänzen. Einzig die finale Policy zählt im Endtest; Entwicklungsbeobachtungen und Infrastrukturdiagnostik erklären, warum sie zustande kam.

Ein eigener Minimal-Loop bleibt als späterer Referenzarm sinnvoll, besonders wenn wir eine exakt kontrollierte Zustandsmaschine oder Context-Assembler untersuchen wollen. OpenCode ist dafür eine gute Quelle und Vergleichsplattform, aber kein Grund, Authentifizierung, Transport, Beobachtungsverarbeitung, Evaluator und Forschungslogik sofort zu einem einzigen System zusammenzuziehen. Der zuerst wertvolle eigene Anteil ist ein kleiner, messbarer Forschungscontroller über einem austauschbaren HarnessAdapter.

## Verifikationsprotokoll

- Onboarding und Hauptbranchzustand gelesen; keine Checkoutänderung im Arbeitsrepo.
- Öffentliches Repository in eigenen Analysecache geklont; Release-Tag fetched und detached auf vollständigen SHA gepinnt.
- Releaseauflösung und Veröffentlichungsangabe online verifiziert.
- Zentrale Codepfade für Loop, Request, Providerauth, Toolausführung, Kontextreduktion, Events, Persistenz, Retry, Usage und Subtasks gelesen.
- Aktuelle OpenCode-Providerdokumentation und offizielle OpenAI-Authentifizierungsdokumentation abgerufen; ihre Aussagen getrennt bewertet.
- Keine Dependencies installiert, kein OpenCode gestartet, keine Credentials gelesen/kopiert, keine Modellendpunkte aufgerufen, kein Spiel ausgeführt. Empirische und Laufzeitfragen bleiben bewusst offen.
