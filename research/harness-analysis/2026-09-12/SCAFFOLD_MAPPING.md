# Tatsächliche Harness-Anbindung unserer Atari-Scaffolds

Read-only-Analyse vom 12. September 2026. Kein Spiel, kein Lerner, keine Änderung eines historischen Versuchs. Die Quellen wurden von vier festgehaltenen Git-Commits exportiert: [scaffold-sources.json](scaffold-sources.json). Die Auswertung dreier vorhandener CLI-Ereignisarchive steht in [historical-event-audit.json](historical-event-audit.json); 24 aufgefundene Launch-Belege und heutige Binary-Identitäten in [binary-provenance.json](binary-provenance.json).

**Die Versionsannahme muss korrigiert werden.** Das heutige `codex` im Shell-Pfad ist das Standalone-Binary 0.144.3, SHA-256 `718724d7221cf1298071ca92411cb74caa8422809154150cedca7b569a4518e3`. Alle 24 hier gefundenen historischen Learner-Launches verwenden ausdrücklich `/Applications/ChatGPT.app/Contents/Resources/codex`. 19 Starts vom 7./8. September zeichnen dessen Hash `a30ec314bbd0e3721632234d07db7c99855db3b9f1e32dbe8c791947f07e7629` auf; fünf Starts vom 10./11. September `c147aa90d34139599711fb568102ceefc6319ca1ac5cb6f4056ca46a1834edd9`.

Das aktuelle App-Binary hat exakt den zweiten Hash und meldet `codex-cli 0.153.4`. Damit lassen sich diese fünf Starts diesem heute prüfbaren Binary zuordnen. Die Version des ersten Hashes wurde nicht ermittelt; eine andere Signatur oder Paketierung kann ebenfalls einen anderen Binary-Hash ergeben. Allein aus einem Hashunterschied folgt keine andere semantische Version. Belegt ist jedoch, dass kein einheitlich eingefrorenes Standalone-0.144.3-Binary für diese gesamte Reihe verwendet wurde. Die Untersuchung von 0.144.3 bleibt als vom Nutzer gewünschte Ausgangsbasis relevant; sie ist keine nachgewiesene Beschreibung jedes historischen Runs.

Der Befund erklärt das Leistungsgefälle nicht automatisch: Die erste starke v4-Policy und die schwachen v5.x-Policies gehören zur selben älteren Hashgruppe; die zweite starke v4-Policy und die schwache v4.2-Linie zur selben neueren Hashgruppe. Der Harness-Build ist eine zusätzliche Vergleichsvariable, keine nachträgliche Universalerklärung.

**Unsere Forschungsharness existiert bereits in wesentlichen Teilen.** Das äußere Gerüst bereitet Kapsel, Versuchsdaten, Budget und finale Testseeds vor. Es startet Codex, bedient den Experimentierbroker, überwacht die Laufzeit, friert die ausgewählte Policy ein und führt eine separate Endauswertung durch. Codex übernimmt den inneren LLM-/Werkzeugzyklus. Diese Trennung ist für eine Migration wertvoll: Das Messinstrument muss nicht zusammen mit dem zu untersuchenden Agenten ausgetauscht werden.

```mermaid
flowchart TD
    K[Koordinator: Vertrag, Kapsel, Seedreservierung] --> S[Supervisor: Budget und Lebenszyklus]
    S --> C[Codex exec: LLM und Werkzeugzyklus]
    C --> X[Sandbox: Shell und öffentliche Python-Werkzeuge]
    X --> M[Datei-Mailbox]
    M --> B[Vertrauenswürdiger Broker]
    B --> J[JAXAtari und öffentliche Projektion]
    J --> B
    B --> M
    M --> X
    X --> C
    S --> F[Nach Lernende: Freeze und separater Final-Evaluator]
```

Die aktuellen Scaffolds binden weder die dynamischen App-Server-Tools noch MCP als Spielschnittstelle ein. Das Modell schreibt oder startet Python, dieser Client übermittelt Anfragen durch Dateien, der Broker gibt öffentliche Resultate zurück. Der Agent muss selbst bestimmen, welche Ausschnitte der Historie er ausgibt und in seine nächste Modellentscheidung übernimmt.

| Komponente | Tatsächliches Verhalten | Bedeutung für eine eigene Pipeline |
|---|---|---|
| Start | `codex exec --ignore-user-config --ignore-rules --ephemeral --skip-git-repo-check ... --json` | Ein einzelner initialer User-Prompt eröffnet den gesamten Lernlauf. Kein eigener mehrstufiger Dialogcontroller. |
| Forschungsanweisungen | Automatisches Projektdokumentladen mit `project_doc_max_bytes=0` ausgeschaltet; Prompt fordert das Lesen von AGENTS/RUN/GAME/TOOLS | Forschungsregeln werden über Dateien und Toolantworten eingebracht. Sie ersetzen nicht automatisch Codex-Basisanweisungen oder Modellkatalogvorgaben. |
| Modell | `model` und `model_reasoning_effort` werden explizit gesetzt | Modellalias/Reasoning sind dokumentiert; vollständiger effektiver Modellkatalog, Systemprompt und Werkzeugmodus fehlen als geschlossene historische Identität. |
| Umgebung | CODEX-Variablen werden außer CODEX_HOME entfernt | Verhindert insbesondere das Erben der Desktop-App-Pipe und Task-Identität, ist aber keine vollständige Bereinigung sämtlicher Provider-/Host-Einflüsse. |
| Isolation | Explizites macOS-Dateisystemprofil: root deny, Kapsel write, minimale Runtime read; Tool-Netzwerk aus; Python 3.12 mit Standardbibliothek | Die Grenze wird durch Codex-Sandboxintegration geprüft. Ein anderer Agent benötigt eine gleichwertige Betriebssystemgrenze, nicht nur Toolberechtigungen. |
| Experiment-API | Python `Environment`, `lab.py`, UUID-Datei-Mailbox, Broker und History-Store | Bereits eine transportierbare öffentliche Domänen-API. Eignet sich als stabiler Kern hinter verschiedenen Harness-Adaptern. |
| Budget | Broker reserviert native Frames vor Ausführung; Supervisor überwacht Wall-Time | Harte Grenzen gehören außerhalb des LLM. Modellaufruf-/Tokenbudgets müssten für neue Vergleiche ergänzt werden. |
| Vorhersagen | `Environment.test_predictions` vergleicht vorher festgelegte Werte mit öffentlichen Verläufen | Eine nützliche Forschungsoperation; der geschützte Modell-Fold evaluiert trotzdem eine Policy und keinen gesonderten vertrauenswürdigen Modellservice. |
| Fehler | Bekannte öffentliche Fehler werden durchgegeben; andere erhalten eine generische Meldung | Schützt private Implementierungsdetails, erschwert aber die Unterscheidung von Infrastruktur- und Kandidatenfehlern. Typisierte öffentliche Fehler wären ein enger Eingriff. |
| Lernen endet | CLI-Prozess endet oder Wall-Time läuft ab; v4 ggf. STOP-Validierung | Ein vom LLM beendeter Coding-Turn wird zum Ende des Forschungslaufs. Die Laufzeit wird nicht automatisch ausgeschöpft; STOP entscheidet nachträglich über die Zulässigkeit. |
| Auswahl/Freeze | `policy.py` wird nach Lernende mit Größe, Hash und weiteren Anforderungen geprüft | Kandidaten können zwischen geschütztem Test und finaler Wahl geändert werden. Explizite Auswahl nach Policy-Hash wäre besser nachzuverfolgen. |
| Telemetrie | CLI-JSON, separates Broker-JSONL, Status, CLI-Hash beim Launch, ausgewählte Runtime-Hashes | Gute Artefaktprüfung, aber kein vollständiger Modellrequest-Trace und keine zeitlich korrelierte Ende-zu-Ende-Ereigniskette. |

Quellstellen: [v2-Supervisor](sources/scaffolds/v2/common/supervisor.py), insbesondere Zeilen 110–160; [v4-Supervisor](sources/scaffolds/v4/common/supervisor.py), [v4.2-Python-/Sandbox-Konfiguration](sources/scaffolds/v42/common/learner_runtime.py), [v5.2-Supervisor](sources/scaffolds/v52/common/supervisor.py), [öffentlicher Client](sources/scaffolds/v42/template/lab.py), [Experiment-API](sources/scaffolds/v42/template/environment.py), [Broker](sources/scaffolds/v42/common/broker.py). Die Zeilennummern beziehen sich auf die kopierten, unveränderten Quellstände; die JSON-Manifeste enthalten die Commitzuordnung.

**Konkrete Beobachtungen aus historischen Runs.** Die drei untersuchten Archive zeigen jeweils genau ein `turn.started` und ein `turn.completed`. Das bestätigt einen einzelnen äußeren CLI-Turn, nicht einen einzelnen LLM-Aufruf. Innerhalb dieses Turns führt Codex viele Modell-/Toolzyklen aus. Die aufgezeichneten abgeschlossenen Items umfassen:

| Run | Shell-Kommandos | Dateiänderungsitems | Agent-Nachrichten | Archivierte Shell-Ausgabezeichen |
|---|---:|---:|---:|---:|
| Ms. Pac-Man v4-Replikat | 107 | 60 | 45 | 258.360 |
| Frostbite v4.2 | 125 | 70 | 52 | 1.318.152 |
| Ms. Pac-Man v5.2 | 48 | 26 | 20 | 701.227 |

Die maximale Ausgabe eines Kommandos umfasst im v5.2-Archiv 408.324 Zeichen. Das ist die archivierte `aggregated_output`, kein Beweis, dass der vollständige Text an das Modell ging: Codex kann Ausgaben auf einem anderen Verarbeitungsschritt kürzen. Ebenso sind keine expliziten Compaction-Items in diesen Exec-JSON-Projektionen enthalten; daraus folgt nicht, dass keine Compaction stattfand. Das Ereignisformat muss anhand der Harness-Implementierung interpretiert werden.

Alle drei Runs beginnen mit einem erfolglosen `rg --files`: `rg` liegt nicht in der öffentlich bereitgestellten PATH-Umgebung. Das ist ein kleines, konkret belegtes Missverhältnis zwischen allgemeinem Coding-Verhalten und unserer minimalen Werkzeugumgebung. Es rechtfertigt einen Capability-Manifest- oder Tool-Verfügbarkeitsfix, aber keine Behauptung über seinen Scoreeffekt. Frostbite v4.2 enthält zusätzlich die drei bereits dokumentierten FileNotFoundErrors im Mailbox-Broker; die anderen beiden geprüften Brokerlogs enthalten keine `request_failed`-Events. Im Frostbite-CLI-Archiv steht zudem ausdrücklich ein Reconnect nach serverseitigem WebSocket-Abbruch vor `response.completed`; der äußere Turn endet später erfolgreich. Dies ist eine weitere direkt beobachtete Infrastrukturfehlerklasse, unabhängig von den Mailboxfehlern.

**Drei Arten von Fehlern sollten künftig gesonderte Ereignisse erhalten.** Erstens erwartete Forschungsresultate wie eine verlorene Episode oder widerlegte Vorhersage. Zweitens Fehler einer geschriebenen Policy, beispielsweise ein ungültiger Rückgabewert. Drittens Infrastrukturfehler wie ein verschwundener Request, ein Transportabbruch oder ein bereits abgearbeiteter Job. Der derzeitige generische Brokertext verhindert teilweise diese Einordnung. Ein neues Protokoll könnte `error_class`, `retryable`, `execution_started`, `charged_frames`, `completed_frames`, `job_id` und `public_diagnostic` enthalten. Ein Wiederholungsversuch braucht eine feste Request-Identität und eine definierte Abrechnungsregel; eine neue UUID allein garantiert keine semantisch einmalige Ausführung.

**Tiefe Integration sollte Entscheidungsgrenzen verbessern, nicht jeden Spielschritt zum LLM-Roundtrip machen.** Die bestehende Python-API kann hunderte Aktionen gebündelt ausführen und öffentliche Verläufe selektiv lesen. Das bleibt wertvoll. Native Harness-Tools sollten ganze Experimente, Kandidatenvergleiche oder gezielte Historienabfragen auslösen. Ein `step`-Tool, das bei jedem Frame erneut das LLM fragt, würde eine andere und wahrscheinlich teurere Aufgabe erzeugen. Ob serialisierte Beobachtung, domänenspezifische Zusammenfassung oder programmierbare Abfrage besser funktioniert, ist selbst eine Methodenvariation.

**Die stabile Grenze für den Umbau liegt zwischen Agent und Forschungsdienst.** Supervisor, Verbrauchsledger, geschützte Seeds, Beobachtungsprojektion und finaler Evaluator bleiben vertrauenswürdig und getrennt. Ein `HarnessAdapter` übersetzt den Agententransport in die vorhandenen öffentlichen Brokeroperationen. Derselbe Forschungsdienst kann zunächst über den bisherigen Codex-Shellweg, dann über Codex-App-Server-Tools und später über OpenCode angesprochen werden. Erst wenn Transport und Abrechnung übereinstimmen, werden Beobachtungskürzung, Kontextpolitik und Auswahlablauf jeweils einzeln geändert.

Ein allgemeines Agentenpaket ersetzt die Forschungsmethodik dabei nicht. Das Entfernen freier Shellmöglichkeiten kann einfache Abläufe stabilisieren, aber auch die selbstständige Konstruktion hilfreicher Analysen und neuer Darstellungen verhindern. Ein fester Beobachtungsfilter kann Kontext sparen und zugleich ein entscheidendes Signal entfernen. Ein hartes Weiterschleifen nach dem ersten Finaltext kann mehr Interaktion erzeugen, aber auch zusätzliche Anpassung an wiederverwendete Seeds. Diese Eingriffe brauchen eigene Verträge und Vergleiche.

**Prüfumfang.** `audit_scaffolds.py` liest vier Quellstände und drei konkrete Ereignisarchive. Die Binary-Inventur umfasst 24 aufgefundene private Startrecords; sie ist keine vollständige Rekonstruktion aller jemals ausgeführten Prozesse. Aktuelle Versionausgaben wurden nur mit `--version` abgefragt. Es wurden weder Auth-Dateien gelesen noch Modelle angesprochen, Spielzustände erzeugt, Seeds reserviert oder bestehende Scaffolds verändert.
