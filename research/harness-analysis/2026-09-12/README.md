# Codex, OpenCode und eine eigene Forschungsharness

Quellenbasierte Bewertung und Umsetzungsentwurf, 12. September 2026. Drei Subagents untersuchten getrennt Codex 0.144.3, den aktuellen Versionsvergleich und OpenCode; der Koordinator analysierte die tatsächlichen Scaffolds und historische Laufbelege. Ein Subagent prüfte anschließend die lokale Provenienz- und Ereignisauswertung unabhängig nach. Keine neuen Entdeckungen, Modelltests, Spiele oder Runtime-Upgrades wurden ausgeführt.

**Meine Einschätzung: Die Idee ist gut, wenn wir sie als Untersuchung einer kontrollierbaren Experimentierschleife formulieren. Die Erwartung, eine eigene Harness müsse überzeugendere Ergebnisse erzeugen, ist hingegen zu stark.** Enge Integration kann Werkzeugfehler, Kontextverluste und unnötige Modellrunden reduzieren. Sie kann ebenso Exploration beschneiden, falsche Abstraktionen fixieren oder zusätzlichen Verwaltungsaufwand erzeugen. Wir sollten zunächst den bereits vorhandenen Forschungsdienst erhalten und den Agentenanteil austauschbar, beobachtbar und schrittweise spezialisierbar machen.

Die ausführlichen Komponentenanalysen sind hier verlinkt:

- [Codex CLI 0.144.3: Architektur, Konfiguration und vorhandene Integrationspunkte](CODEX_01443.md)
- [Codex 0.144.3 → 0.154.0, tatsächlicher Restvergleich ab 0.153.4 und Alpha-Abgrenzung](CODEX_DELTA.md)
- [OpenCode 1.18.30: Loop, Plugins, Kontext, Provider, Isolation und Kostenmessung](OPENCODE.md)
- [Unsere Scaffolds: tatsächlicher Kontrollfluss und historische Ereignisbelege](SCAFFOLD_MAPPING.md)
- [Konkreter Implementierungs- und Vergleichsplan mit Abnahmekriterien](UMSETZUNG.md)

**1. Eine zentrale Ausgangsannahme stimmt für die gefundenen Runs nicht.**

Im Shell-Pfad befindet sich tatsächlich `codex-cli 0.144.3`. Die gefundenen Learner-Launches verwendeten jedoch einen anderen absoluten Pfad: `/Applications/ChatGPT.app/Contents/Resources/codex`.

| Lokaler Beleg | Nachgewiesene Identität |
|---|---|
| Heutiges Standalone-Codex im PATH | 0.144.3, SHA-256 `718724d7…518e3` |
| 19 archivierte Starts vom 7./8. September, darunter v2 | App-Binary, SHA-256 `a30ec314…7629`; historische Version nicht ermittelt |
| 5 archivierte Starts vom 10./11. September | App-Binary, SHA-256 `c147aa90…edd9` |
| Heutiges App-Binary | Gleicher vollständiger Hash `c147aa90…edd9`, meldet 0.153.4 |

Die fünf neueren Starts lassen sich daher dem heute überprüfbaren 0.153.4-Binary zuordnen. Ein anderer Hash beim älteren Build allein beweist keine andere Versionsnummer, weil Paketierung/Signierung ebenfalls Unterschiede verursachen können. Die Annahme eines einheitlichen Standalone-0.144.3-Binaries über alle Runs ist dennoch widerlegt. Der gewünschte 0.144.3-Quellvergleich bleibt sinnvoll, darf aber nicht als tatsächliche Historie aller Learner erzählt werden. [Alle 24 Startbelege und vollständigen Hashes](binary-provenance.json)

Das entwertet die bisherigen Scores nicht. Gute und schwache Policies existieren innerhalb derselben Binary-Hashgruppe. Es ergänzt eine bislang unzureichend behandelte Versuchsvariable. Auch der bisherige ausgewählte Runtime-Freeze belegt nicht automatisch eine durchgängig identische Harness über verschiedene Runs.

**2. Welche Versionen und welche Blackbox wurden untersucht?**

| Gegenstand | Version | Festgehaltener Source-Commit |
|---|---|---|
| Gewünschte Codex-Basis | 0.144.3 | `78ad6e6bfd1d3b6a209acd3ef82172a96b25179c` |
| Zum beobachteten neueren App-Binary passende öffentliche Versionsbasis | 0.153.4 | `3d2ee51ca2d5db578f328aa75e20aa22c0197c9a` |
| Neuester stabiler Codex-CLI-Release beim Abruf | 0.154.0, 9. September | `6b9826e3aa83b1a5947db50f4332cb9c65f1b340` |
| Separater neuester Codex-Prerelease | 0.155.0-alpha.3.10, 11. September | `f5e8906cd6ccfdd6e6f61c8ce44ea6b1ef1912c0` |
| Neuester stabiler OpenCode-Release beim Abruf | 1.18.30, 9. September | `3104c1428ec91f809e5ab86631300de41eb6952e` |

[Codex-Releases](https://github.com/openai/codex/releases/tag/rust-v0.154.0), [OpenCode-Release](https://github.com/anomalyco/opencode/releases/tag/v1.18.30). Eine passende öffentliche Versionsbasis ist keine Reproduktion des signierten Desktop-Builds; wir haben keine Builds erzeugt oder Binärgleichheit mit GitHub-Artefakten nachgewiesen.

Codex CLI ist quelloffen; seine lokale Steuerung ist einlesbar. Daraus folgt nicht, dass Modellgewichte, serverseitiges Routing, dynamische Katalogvorgaben oder Remote-Compaction ebenso offen oder vollständig fixierbar wären. Eine eigene Harness gewinnt Kontrolle über lokale Entscheidungen. Sie ersetzt diese serverseitigen Komponenten bei Nutzung desselben Dienstes nicht.

**3. Wir haben bereits mehr eigene Harness, als die bisherige Blackbox-Sicht nahelegt.**

Unsere Seite besitzt Kapselvorbereitung, öffentlichen Sensor, Broker, Interaktionsbudget, Historie, Foldzugriff, Supervisor, Freeze und Endauswertung. Codex liefert den inneren Agentenloop: Instruktionsaufbau, Modellrequests, Toolauswahl/-ausführung, aktive Historie, Kürzung/Compaction und Turnende.

```mermaid
flowchart LR
    A[Eigener Forschungscontroller] --> H[Austauschbarer Harness-Adapter]
    H --> C[Codex-App-Server]
    H --> O[OpenCode-Server]
    H --> L[Später: eigene LLM-Schleife]
    C --> P[Öffentliche Experiment-API]
    O --> P
    L --> P
    P --> B[Vertrauenswürdiger Broker und Spielruntime]
    A --> E[Getrennter Freeze und Final-Evaluator]
```

Die sinnvolle Weiterentwicklung ist daher nicht, den gesamten Stack neu zu erfinden. Wir können das bestehende Messinstrument beibehalten und an der Verbindung zwischen Modellentscheidung, Werkzeuggebrauch und Evidenz arbeiten.

**4. Was die Codex-Analyse konkret verändert.**

Erstens ist unser natürlicher Forschungsprompt nur eine Instruktionsschicht. Schon 0.144.3 enthält allgemeine Coding-Basisanweisungen und modellabhängige Vorgaben. Unsere Dateien werden nach dem Start mit Tools gelesen; sie sind nicht automatisch eine dauerhafte, separat privilegierte Forschungszustandsmaschine. Ein kurzer Vertrag als explizite Entwicklerinstruktion wäre möglich, verändert aber dessen Rolle und ist als eigene Intervention zu behandeln.

Zweitens fixiert selbst ein identisches CLI-Binary nicht den Modellinput. Der Modellkatalog kann vom Backend oder aus einem Cache kommen und enthält mehr als Modellnamen: Basisinstruktionen, Kontextgrößen, Werkzeugmodus, Multi-Agent-Version und weitere Fähigkeiten. Im gebündelten 0.144.3-Katalog wählt Sol beispielsweise Code-Mode-only und Multi-Agent v2. Diese Modellwerte können generische Featureflags überstimmen. Eine vermeintlich abgeschaltete Funktion ist daher erst dann als aus zu betrachten, wenn das effektive Toolangebot und der Request dies bestätigen.

Drittens sind die Isolationsflags enger als ihre Namen nahelegen: `--ignore-user-config` macht den User-TOML-Layer leer, entfernt aber nicht automatisch alle Skillquellen. `--ignore-rules` betrifft bestimmte Execpolicy-Layer. `--ephemeral` bedeutet keine Sessionpersistenz, nicht die Abwesenheit aller globalen Metadaten. Ein gesandboxter Shellprozess kann private Dateien korrekt nicht lesen, während der vertrauenswürdige CLI-Host zuvor Skillmetadaten gesammelt hat. Das ist eine **mögliche Kontexteinwirkung, keine nachgewiesene Kontamination unserer historischen Runs**. [Exakte Quellpfade und Grenzen](CODEX_01443.md)

Viertens enthält Codex schon in der alten Referenz die gewünschten Integrationspunkte: Dynamic Tools im App-Server, MCP, Stop-Hooks, veränderbare Instruktionen, Kontextparameter, effektive Config-Lockfiles und Modellrequest-Traces. Unser bisheriger `exec --json`-Weg schöpft diese Möglichkeiten nicht aus. Ein Upgrade ist keine Voraussetzung für einen ersten nativen Experimentadapter.

Fünftens ist unsere Telemetrie unvollständig für diese neue Forschungsfrage. `--json` ist eine Projektion, keine vollständige Aufzeichnung jedes Modellinputs oder Kontextwechsels. Usage wird im alten Adapter insbesondere erst mit erfolgreichem Turnabschluss ausgegeben; daher können nach Abbruch genaue Tokens fehlen. Ein App-Server-Client kann laufende Nutzungsereignisse übernehmen. Die vorhandene Trace-Umgebungsvariable würde unser Supervisor derzeit entfernen und müsste gezielt zugelassen werden.

**5. Hätte die neueste Codex-Version die Ergebnisse verbessert?**

Das lässt sich ohne neue Vergleichsläufe nicht behaupten. Die Quelle erlaubt eine engere Einschätzung:

| Änderung oder Möglichkeit | Mögliche Wirkung | Einordnung für unsere Runs |
|---|---|---|
| Unified Exec, fortbestehende Prozesse und `write_stdin` | Andere Warte-/Ausgabesemantik für lange Experimente | Im großen 0.144.3→0.154-Vergleich relevant; schon in 0.153.4 vorhanden. |
| Unbegrenzte Retries bestimmter Verbindungsfehler | Überbrückt Ausfälle oder verbraucht das gesamte Walltime-Budget wartend | Ebenfalls schon in 0.153.4; externe Watchdogs bleiben nötig. |
| Verbesserte Compaction-Annotationen/Bildbudgets | Andere Erhaltung oder Kürzung von Evidenz | Mechanismus belegt; Ausmaß in unseren objektbasierten Runs nicht gemessen. |
| `update_plan` nun opt-in | Verändertes Toolangebot | Schon in 0.153.4; keine Gleichsetzung mit fehlender Denkplanung. |
| Experimentelle Kontextverwaltung | Eigene Kontextwechsel, Notizen und History-Zugriff | Opt-in und modell-/authabhängig; nicht pauschal für Sol verfügbar. |
| Native Domänentools und Stop-Gates | Weniger Aufruffehler, bessere Abschlussprüfung | Integration nötig; wesentliche Grundlagen schon in 0.144.3. |
| Aktuelle Worktree-, Voice-, UI- und viele Guardian-Funktionen | Wertvoll in anderen Einsatzarten | Für unseren frischen, ephemeren, nicht interaktiven Learner überwiegend kein direkter Wirkpfad. |

Der praktisch relevante Restvergleich **0.153.4→0.154.0** ist wesentlich kleiner: unter anderem Ausführungs-/Sandboxpfade, zusätzliche Gates für TTY oder Kontextfeatures, modellabhängige Instruktionen und Pluginaktualisierung. Die Alpha-Version enthält weitere interessante Kontext-/Katalog-/Telemetrieänderungen; sie werden nicht als bereits stabile Fähigkeiten verkauft. [Detaillierte Deltaanalyse](CODEX_DELTA.md)

**6. Warum OpenCode attraktiv ist – und welche Gleichsetzungen scheitern.**

OpenCode stellt viele Eingriffspunkte unmittelbar als TypeScript-Plugins/Hooks bereit: System-/Nachrichtentransformation, Parameter, Tool-before/-after, eigene Tools, Compaction sowie einen headless Server mit SDK. Das ist für schnelle Forschungsvarianten attraktiv. Eine eigene harte Phasensteuerung oder exakt nachgebildete Codex-Semantik ist trotzdem nicht beliebig durch ein Plugin herstellbar; dafür kann ein äußerer Controller oder später eine kleine Patchserie nötig werden.

Die OpenAI-Codex-Abonnementanmeldung ist in 1.18.30 eingebaut. OpenCode dokumentiert ChatGPT Plus/Pro und besitzt OAuth-/Refresh-/Backendrouting-Code. Das unterstützt die praktische Machbarkeit eines solchen Vergleichs, ist aber keine allgemeine Zusage, dass jeder beliebige selbstgebaute Backendclient dauerhaft denselben Zugang erhält. Die Abonnementkosten sind ein sinnvoller Betriebsgrund, kein wissenschaftlicher Nachweis gleicher Compute-Ressourcen. [OpenCode-Providerdokumentation](https://opencode.ai/docs/providers/#openai), [OpenAI-Authentifizierung](https://learn.chatgpt.com/docs/auth)

Zwei konkrete Unterschiede sind unverzichtbar:

- **OpenCode-Permissions sind keine Betriebssystem-Sandbox.** Plugins und lokale Tools laufen im Hostprozess. Unsere Source-/Holdout-Isolation muss extern erhalten bleiben und alle Datei-/Such-/Shellpfade abdecken. Für das Modell veränderbare Plugin-Dateien wären keine geeignete Erweiterungsstelle. [Eigenes Sicherheitsmodell](https://github.com/anomalyco/opencode/blob/3104c1428ec91f809e5ab86631300de41eb6952e/SECURITY.md#L13-L20)
- **OpenCode verändert Modellinput und Messdefinitionen.** Eigene Systemprompts, Providertransformationen, Toolkürzung, automatische Compaction und Tokenzählung unterscheiden sich. Ältere Tooloutputs werden vor der Compaction auf 2.000 Zeichen begrenzt; der Zusammenfasser sieht daher nicht zwingend die ganze Evidenz. OAuth-Modellpreise werden auf null gesetzt. Die Kostenanzeige ist kein Compute-Maß. [Komponentenbelege](OPENCODE.md)

Schon ein Vergleich mit identischem Modellnamen und denselben Dateien ist damit ein Vergleich zweier Gesamtpakete, kein isolierter Test einer einzelnen Harnesskomponente. Er bleibt nützlich, wenn er genau so benannt wird. Für kausale Aussagen brauchen wir kleinere, möglichst innerhalb derselben Engine vorgenommene Eingriffe.

**7. Kritische Präzisierung eurer These.**

Die produktive Hypothese wäre: „Eine explizite Einbettung von Experimentzustand, Toolverträgen und öffentlicher Evidenz erhöht bei festgelegten Ressourcen die Zahl gültiger, informativer Versuche und möglicherweise die Qualität unabhängig entdeckter Policies.“ Diese Hypothese nennt Mechanismen und messbare Zwischenziele. „Eigene Harness ergibt bessere Scores“ überspringt diese Kette.

Die vorgeschlagene Diagnose „Schwäche auf beiden Harnesses bedeutet Methodenschwäche, nur auf einer bedeutet Infrastrukturproblem“ gilt nicht allgemein. Methoden und Infrastruktur wechselwirken. Dieselbe lange Modelldokumentation kann unter einer Kontextstrategie funktionieren und unter einer anderen entscheidende Gegenbeispiele verlieren. Eine gute Idee kann durch eine abgeschnittene Beobachtung scheitern. Umgekehrt können beide Engines denselben Sensorfehler oder dieselben Modellprioren teilen. Übereinstimmung und Differenz alleine identifizieren die Ursache nicht.

Unsere Belege liefern bereits konkrete, engere Ansatzpunkte: In drei geprüften Runs fehlt `rg` trotz erster entsprechender Aktion. Frostbite enthält Mailboxfehler und einen später erfolgreich überwundenen WebSocket-Abbruch. Dagegen ist fragile Ms.-Pac-Man-Navigation eine aus Policy und Verhalten abgeleitete methodische Hypothese. Wir sollten diese Klassen über ihre jeweiligen Tests unterscheiden, nicht über das Endscore-Muster zweier Agentenpakete. [Ereignisaudit](historical-event-audit.json)

Auch Reduktion ist nicht automatisch Verbesserung. Allgemeine Coding-Werkzeuge erlauben dem Learner, bislang unbekannte Analyseverfahren zu schreiben. Ein zu enges Toolmenü kann diese Stärke beseitigen. Ein vorgeschriebenes Weltmodellformat kann nützlich sein oder den Learner zum Ausfüllen von Feldern statt zum Überarbeiten einer falschen Darstellung bringen. Deshalb zunächst formale Zuverlässigkeit verbessern, anschließend inhaltliche Forschungssteuerung separat variieren.

**8. Umsetzung und Entscheidungsregel.**

Ich würde zunächst einen kleinen eigenen Forschungscontroller mit unverändertem Broker bauen, darüber zwei Adapter: Codex-App-Server und OpenCode-Server. Historischer Shellweg, native Experimenttools, Evidenzprojektion und Stoppsteuerung werden als aufeinanderfolgende Varianten geprüft. Erst wenn diese Schnittstellen eine messbare Grenze zeigen, rechtfertigt sich ein eigener innerer Modellloop oder Fork. Der konkrete Dateientwurf, die Zustandsmaschine, Tests und Versuchsmatrix stehen in [UMSETZUNG.md](UMSETZUNG.md).

Die Entscheidung sollte zwei Ergebnisarten getrennt betrachten: technische Zuverlässigkeit und Qualität der Entdeckung. Weniger Transportfehler bei unverändertem Score ist bereits ein nützlicher Infrastrukturgewinn. Höhere Scores in einem einzelnen Lauf beweisen noch keine verlässlichere Methodik. Erst mehrere unabhängige Läufe, gemeinsamer externer Evaluator, vollständige Kostenbilanz und kontrollierte Unterschiede tragen die stärkere Aussage.

**Prüfumfang und Grenzen:** Drei quellenbasierte Teilanalysen; Source-Tags/SHA fixiert; vier Scaffoldstände exportiert; drei gespeicherte Eventarchive ausgewertet; 24 Launchrecords inventarisiert; lokale Versionausgaben und Hashes geprüft. Keine Nachbildung des geschlossenen Backends, kein vollständiger Sicherheitsaudit und kein empirischer Codex/OpenCode-Leistungsvergleich. Der Gegenstand dieser Arbeit ist die belastbare Begründung und Ausgestaltung dieses nächsten Experiments.
