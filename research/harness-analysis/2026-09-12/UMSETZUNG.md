# Umsetzungsentwurf: ein kontrollierbarer Forschungsloop über austauschbaren Harnesses

Entwurf vom 12. September 2026, nicht implementiert oder gestartet. Er baut auf [Quellenanalyse und Bewertung](README.md) auf. Ziel ist zunächst eine überprüfbare Integration, anschließend ein fairer Vergleich und erst danach gegebenenfalls ein eigener innerer LLM-Loop.

**1. Der erste eigene Baustein ist der Forschungscontroller.**

Der Controller besitzt den Run-Vertrag und den Lebenszyklus, aber keine Spielstrategie. Er verbindet einen `HarnessAdapter` mit dem vorhandenen öffentlichen Broker. Modellaufrufe, Authentifizierung und kontextspezifische Enginefunktionen bleiben zunächst bei Codex oder OpenCode. Der finale Evaluator läuft weiterhin außerhalb des Learners. Diese Architektur macht die Harness austauschbar, ohne gleichzeitig Spielruntime, Beobachtungsrechte oder Erfolgsmessung zu verändern.

Vorgeschlagene Module, keine existierenden APIs:

```text
research/harness/
  contracts/       RunSpec, HarnessSpec, ExperimentRequest, PublicResult
  controller/      Zustandsmaschine, Fristen, Hardstop, Recovery
  adapters/        CodexExec, CodexAppServer, OpenCodeServer
  broker_gateway/  öffentliche Schemas, Job-IDs, Autorisierung, Projektion
  evidence/        append-only Ereignisse, Artefaktverweise, Usage-Normalisierung
  fixtures/        geskriptetes Modell, synthetischer Broker, Crashfälle
```

Die Forschungsmethodik ist separat konfigurierbar. Ein erster Controller übernimmt nur existierende Pflichten. Spätere Versionen können Hypothesen-/Vorhersage-/Vergleichsschritte verbindlich machen. Wenn Transport, Kontextpolitik und Methodik getrennt implementiert sind, lassen sich diese Veränderungen später auch getrennt untersuchen.

**2. Zuerst eine tatsächliche Baseline rekonstruieren und einfrieren.**

Ein `HarnessSpec` sollte die folgenden Identitäten enthalten:

| Bereich | Aufzuzeichnen |
|---|---|
| Ausführbare Harness | Absoluter Pfad, aufgelöster Pfad, Binary-SHA, Versionausgabe, Source-SHA soweit belegbar, Buildherkunft |
| Backend | Provider, Zugangstyp Abo/API, konkreter Modellbezeichner, Reasoning, Service-Tier und verfügbare Request-/Model-Metadaten |
| Effektive Konfiguration | Alle aufgelösten Config-Layer, relevante Defaults und Feature-/Modellcapabilities |
| Instruktionen | Tatsächlich zusammengesetzter Initialprompt und Änderungen; Rollen und Reihenfolge; Inhalts-/Schemahashes |
| Tools | Effektives vollständiges Angebot, Toolnamen, Schemata, Beschreibungen, Reihenfolge, Toolmodus, Parallelitätsregeln |
| Kontext | Fenster, Outputlimits, Kürzung, Compactionpfad, Retention; jede tatsächlich gesendete Evidenzprojektion |
| Rechte | Betriebssystemprofil, lesbare/schreibbare Wurzeln, erlaubte Netzwerkpfade, Kindprozessumgebung |
| Forschung | Scaffold-/Sensor-/Broker-/Evaluator-SHAs, Seed- und Foldvertrag, Frame-/Zeitlimits, unabhängiger oder kumulativer Start |
| Erweiterungen | Skills, Hooks, Plugins, MCP-Server samt Versionen, Konfiguration und geladenen Inhalten |

Keine Zugangstokens oder Geheimnisse speichern. Nutzungszahlen und öffentlich erlaubte Modellinputs dagegen ausdrücklich erfassen. Private Requesttraces bleiben im Koordinatorbereich, außerhalb der Kapsel. Die tatsächlich übertragene Anfrage kann aus Gründen der Transportfortsetzung von einer logisch vollständigen Trace-Repräsentation abweichen; diese zwei Identitäten nicht verwechseln.

Codex bietet bereits Config-Lock- und Inferenztrace-Hilfen. Der Supervisor müsste die Trace-Umgebungsvariable gezielt weiterreichen. Für OpenCode wird nach allen Plugin-/Providertransformationen instrumentiert. Weder „Configdatei identisch“ noch „Agentprompt identisch“ reicht als Test. Wo der Anbieter einen veränderlichen Modellalias oder serverseitige Verarbeitung nicht pinnen lässt, bleibt dieser Teil explizit unkontrolliert.

Die bisherige 0.144.3-PATH-Binary und die nachgewiesene 0.153.4-App-Binary sind getrennte Referenzen. Die aktuelle Appinstallation darf nicht als unveränderliche künftige Experimentdatei behandelt werden; ein zukünftiger Run sollte eine bewusst ausgewählte, separat eingefrorene ausführbare Version benutzen. Diese Analyse hat keine solchen Kopien installiert oder Starts durchgeführt.

**3. Einen kleinen Domänenvertrag definieren.**

Folgende konzeptionelle Operationen sind sinnvoll:

- `capabilities`: verfügbare Werkzeuge, öffentliche Beobachtung und erlaubte Operationen; verhindert beispielsweise die falsche Annahme, `rg` sei vorhanden.
- `experiment.start`: Kandidat-Hash, öffentliche Parameter, Entwicklungsfold, gewünschter Horizont, feste Request-ID.
- `experiment.status` beziehungsweise `await`: Jobstatus und bestätigter Verbrauch, ohne erneut auszuführen.
- `history.query`: selektive, verlustfrei referenzierbare Ausschnitte aus bereits erlaubter öffentlicher Historie.
- `candidate.compare`: vorab bezeichnete Kandidaten und Vergleichsbedingungen; nicht heimlich neue Scores erzeugen.
- `candidate.select`: expliziter Hash des endgültig vorgesehenen Artefakts.
- `run.submit`: formale Prüfung des bereits vereinbarten Abschlussvertrags; endgültiger Freeze bleibt beim Supervisor.

Diese Liste ist ein Entwurf, keine behauptete fertige Codex-/OpenCode-Konfiguration. Die tatsächliche API sollte aus den bestehenden Brokeroperationen abgeleitet werden. Der Angleichungsarm darf keine zusätzliche Messfunktion, neue Beobachtung oder neue Seedfreiheit erhalten. Neue Komfortfunktionen mit inhaltlicher Vorauswahl sind eigene methodische Treatments.

Bei einer Operation sind drei Dinge getrennt: Anfrage akzeptiert, Spielinteraktion begonnen und Ergebnis dauerhaft gespeichert. Die gleiche Request-ID muss denselben Job bezeichnen. Nach einem Transportabbruch entscheidet der Status dieses Jobs, ob ein Ergebnis abzuholen oder ein abgebrochener Versuch zu berichten ist. Ein blind wiederholter Toolcall darf nicht erneut Frames verbrauchen. Bereits ausgeführte Teilframes bleiben verbraucht und beobachtete Seeds bleiben benutzt.

Die Resultathülle sollte Schema-/Version, Run-/Job-/Request-ID, Policy-Hash, Status, öffentliche Ergebnisse, Artefakt-/Historienverweise, angeforderte/reservierte/verbraucht-bestätigte Frames und typisierte Fehler enthalten. Für Fehler sind beispielsweise `candidate_error`, `invalid_request`, `budget_exhausted`, `broker_failure`, `transport_failure` und `cancelled_after_execution` zu unterscheiden. Private Spielzustände oder interne Pfade werden dadurch nicht offengelegt.

**4. Der Lebenszyklus muss außerhalb der freien Modellantwort liegen.**

```mermaid
stateDiagram-v2
    [*] --> Prepared
    Prepared --> Preflight
    Preflight --> Learning: Vertrag und Isolation geprüft
    Preflight --> Failed: ungültige Umgebung
    Learning --> Submission: expliziter Abschluss
    Submission --> Learning: behebbarer Vertragsfehler, Budget verbleibt
    Submission --> Freeze: formale Annahme
    Learning --> BudgetStop: hartes Limit
    Learning --> Interrupted: Abbruch oder nicht behebbarer Infrastrukturfehler
    BudgetStop --> Freeze: nach vorab festgelegtem Vertrag
    Interrupted --> Archived
    Freeze --> Evaluation
    Evaluation --> Archived
    Failed --> Archived
    Archived --> [*]
```

Ein vom Modell erzeugter Finaltext ist damit ein beobachtetes Ereignis und nicht zwangsläufig die Behauptung, der Forschungsauftrag sei erfüllt. Zunächst darf ein Gate lediglich bestehende Formpflichten prüfen, etwa eine fehlende Policy oder ein ungültiges STOP-Schema. Eine weitergehende Aufforderung, zusätzliche Experimente auszuführen, verändert die Methodik. Zahl solcher Fortsetzungen und alle dabei entstehenden Kosten gehören in die Bilanz. Es gibt keine automatische Freigabe weiterer geheimer Tests.

**5. Abnahmetests vor jedem Spielversuch.**

| Test | Akzeptanzkriterium |
|---|---|
| Geskripteter Modell-/Brokerverkehr | Gleiche zulässige Anfrage erzeugt über beide Adapter denselben öffentlichen Brokerauftrag und dieselbe Abrechnung. Kein echter Modellrequest nötig. |
| Schema-/Policyfehler | Präzise öffentliche Fehlerklasse; keine Frames bei Vorabvalidierungsfehlern. |
| Crashmatrix | Abbruch vor Reservierung, danach, nach Teilverbrauch und nach Ergebnisablage: keine doppelte Ausführung/Abrechnung beim Reconnect. |
| Parallelität | Gleichzeitige Anfragen können Gesamtbudget und Workerlimit nicht überschreiten. |
| Harte Grenzen | Watchdog stoppt auch wartende Providerverbindungen und hängende Kindprozesse; keine verwaisten Worker nach Freeze. |
| Zugriffsrechte | Private Runtime, Final-Seeds und Zugangsdaten bleiben über Shell, native Read/Search, MCP, Symlinks und Pluginreload tatsächlich unlesbar. |
| Pluginintegrität | Learner kann keine hostseitig importierten Adapter-/Tooldateien verändern. |
| Requestidentität | Manifest stimmt mit tatsächlichem Modellinput nach allen Transformationen überein; Geheimnisse ausgeschlossen. |
| Evidenzverlust | Synthetische relevante Marker vor/hinter Kürzungsgrenzen; normale Toolkürzung und Compaction getrennt testen und verlustbehaftete Projektion kenntlich machen. |
| Ereignisrekonstruktion | Verpasste Live-Events werden gegen persistierte Sessiondaten und externes Ledger abgeglichen; SSE allein genügt nicht. |
| Usage | Titel-, Compaction-, Retry- und Child-Aufrufe soweit messbar dem Run zugeordnet; Input/Cache/Output/Reasoning nach einheitlichen Definitionen. |

Die Tests belegen die Integration, nicht ihre Spieleleistung. Geskriptete Tests können Compaction-Ereignisse und Transformationspfade simulieren; die semantische Qualität einer echten modellbasierten Zusammenfassung benötigt einen gesondert budgetierten Modelltest. „Keine Spielframes“ ist nicht automatisch „kein Compute“.

**6. Die empirischen Arme klein halten.**

Zunächst gleiche Spielruntime, gleiche Informationsrechte, gleicher öffentlicher Broker, gleicher externer Evaluator, nach Möglichkeit derselbe tatsächliche Modell-/Zugangspfad und dieselben Limits. Unvermeidbare Request-/Providerunterschiede werden dokumentiert.

| Arm | Änderung gegenüber Bezugspunkt | Aussage, die er tragen kann |
|---|---|---|
| C0 | Eingefrorenes, instrumentiertes Codex mit bisherigem Shellweg | Neue sauber dokumentierte Referenz, keine rückwirkende Wiederherstellung fehlender historischer Metadaten. |
| C1 | Dieselbe Codex-Engine, öffentlicher Broker als native Tools | Nutzen der Werkzeuganbindung innerhalb einer Engine. |
| O0 | OpenCode, möglichst angeglichene Eingaben, bisheriger Shellweg | Vergleich der verbleibenden Gesamtpakete; kein isolierter Tool- oder Promptvergleich. |
| O1 | Dasselbe OpenCode wie O0, nativer Brokeradapter | Integrationseffekt innerhalb OpenCode. |
| C2/O2 | Jeweils strukturierter Forschungszustand und definierte Kontextprojektion | Kontext-/Gedächtnisintervention bei festgehaltener Engine und öffentlicher Rohdatenbasis. |
| M | Optional später: eigene minimale Modellschleife | Nutzen bzw. Kosten der verbleibenden allgemeinen Enginefunktionen. |

Nicht alle Arme sofort ausführen. C0/C1 sind der engste erste empirische Vergleich. O0/O1 folgen, sobald die Null-Spiel-Abnahme und der Zugangsabgleich bestehen. C2/O2 und eine stärker erzwungene Forschungsroutine sollten getrennt gestartet werden. Ein voller Harness×Methodik-Vergleich ist später sinnvoller als ein einzelner großer Vorher/Nachher-Umbau.

Jeder Lernlauf startet in einer frischen Kapsel. Wiederholte Spiele derselben Policy sind keine unabhängigen Entdeckungen. Eine kleine Pilotserie kann die Streuung und technische Machbarkeit abschätzen; die Zahl der eigentlichen Replikate sollte danach anhand sinnvoller Effektgrößen und verfügbarer Mittel geplant werden. Ein Beispiel von drei Runs pro Arm wäre ein Pilot, kein belastbarer Standardumfang für allgemeine Überlegenheit.

Zeitfenster und Ausführungsreihenfolge zwischen Armen randomisieren oder blocken, gleiche CPU-Workerzahl verwenden und gemeinsame Abonnementquoten berücksichtigen. Andernfalls können Anbieterlast, Caches oder Quoten den Walltimevergleich systematisch verschieben. Gleiche beobachtete Tokenzahlen garantieren keine identischen Hardwarekosten; sie sind eine messbare Ressource neben Wall-Time und Spielframes.

Finalpanels werden wie bisher vorher reserviert und erst nach unabhängigem Freeze geöffnet. Ein gemeinsames, vorab reserviertes Panel erlaubt gepaarte Vergleiche, sofern alle Kandidaten vor Ergebnissicht eingefroren sind. Kandidatenauswahl anhand dieses Panels verbraucht dessen Bestätigungscharakter; ein später ausgewählter Gewinner braucht für neue Bestätigung neue Daten. Abbrüche und zensierte Episoden bleiben enthalten und beschriftet.

**7. Erfolg auf zwei Ebenen messen.**

Die technischen Hauptgrößen sind gültige Experimente pro Zeit-/Modellbudget, Zeit bis zum ersten brauchbaren Experiment, Schema-/Transport-/Kandidatenfehler, Wiederholungsverbrauch, Zeitanteile von Inferenz/Tools/Broker/Warten und wiederherstellbarer Evidenzstand. Modellinputmenge muss nach sämtlichen Kürzungen gemessen werden; archivierte Shellzeichen sind kein Ersatz.

Die wissenschaftlichen Größen sind die Verteilung vollständiger finaler Episodenreturns pro unabhängiger Entdeckung, vorab definierte Fähigkeiten wie Labyrinthleerungen sowie die Anzahl überprüfter und tatsächlich revidierter Hypothesen. Eine formal ausgefüllte Modellkarte ist kein Wirksamkeitsmaß. Für kurzfristige Verbesserungen können feste Policy-/Diagnosefixtures sinnvoll sein, aber deren Ergebnisse dürfen nicht als erfolgreiche Neuentdeckung ausgegeben werden.

**Entscheidungsregel:** Wenn C1 technische Fehler klar reduziert, ohne neue Informationsrechte einzuführen, behalten wir den Adapter unabhängig von einem spektakulären Scoregewinn. Wenn OpenCode anschließend denselben öffentlichen Vertrag zuverlässig erfüllt und Kontextinterventionen leichter prüfbar macht, ist es eine geeignete Forschungsplattform. Ein eigener innerer Loop lohnt sich, wenn eine konkret benannte Steuerungs-/Beobachtungsanforderung in beiden Engines nur mit unverhältnismäßigem Aufwand oder unkontrollierbarer Semantik erreichbar ist. Der Neubau folgt dann einer gemessenen Anforderung statt der Hoffnung auf allgemein bessere Autonomie.
