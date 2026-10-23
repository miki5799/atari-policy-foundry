# Vollständige JAXAtari-Portierungsmatrix

Stand: 19. Oktober 2026. Bestandsaufnahme gegen `main@90988457` und die lokal verfügbaren Quellen. **Planung und Quellprüfung; keine vollständige Portierung durchgeführt.**

Ziel ist eine gemeinsame Implementierung der vorhandenen JAXAtari-Verträge, mit expliziten Profilen für tatsächlich unterschiedliche Verfahren. Die jüngsten Codex-Paperverfahren sind Forschungsstränge unter mehreren. Weder ihr Controller noch ihre Evaluationsregeln werden zum allgemeinen wissenschaftlichen Standard erklärt. Worktrees bleiben Werkzeuge paralleler Entwicklung.

## Umfang und Lesereihenfolge

Die Matrix umfasst **93 Komponenten-/Vertragszeilen**, nicht 93 eigenständige Scaffolds: 31 klassische Varianten, 38 Baseline-/Betriebskomponenten und 24 neuere Backend-/Paper-/Speichermerkmale. Überlappende Komponenten sind bewusst quer zu Versionsfamilien erfasst.

| Dokument | Inhalt |
|---|---|
| [Aktueller Konsolidierungsstand](../../../../docs/CORE_CONSOLIDATION.md) | Heutiger Umfang und offene Entscheidungen; die Matrix ist ein historisches Inventar |
| [CLASSIC.md](CLASSIC.md) | v1–v5.2, Werkzeuge, Beobachtungs-/Aktionsverträge, Budgets, Folds, Abschluss und Spielzweige |
| [OPERATIONS.md](OPERATIONS.md) | A–A3.2, Foundation, Pi, Telemetrie, Capabilities, Journal und Diagnosen |
| [RECENT.md](RECENT.md) | OpenCode, kontrollierte Suche, Informationsprofile, Speicher und Abgrenzung zu OCAtari |
| [MATRIX.json](MATRIX.json) | Detailverträge, Quellpfade, exakte Commits, Branchzuordnungen und Portierungsentscheidungen |
| [REFERENCE_INDEX.json](REFERENCE_INDEX.json) | Vollständiger Referenzbestand, Runquellen, Metadatenfamilien, Diagnosen und ausgeschlossene Nachbarbestände |

Abgedeckt sind **154 nicht als History benannte lokale Branches**, einschließlich abgegrenzter Nachbarbestände; insgesamt **506 lokal bekannte Git-Refs** (275 Heads, 8 Tags, 223 gecachte Remote-Refs), **99 unterschiedliche Scaffold-Unterbäume**, **50 auflösbare Quellenpins aus dem Run-Katalog** und dessen **229 Datensätze in 38 Metadatenfamilien**. Letztere sind weder 229 unabhängige Experimente noch 38 geprüfte Methodenfamilien. Sechs Datensätze haben kein aufgezeichnetes Familienlabel; dieses wird nicht nachträglich erfunden.

Vollständig bedeutet hier: alle entdeckten Referenzen und aufgezeichneten Runquellen sind zugeordnet oder ausdrücklich abgegrenzt. Es bedeutet nicht, dass jeder Zwischencommit, unversionierte Code oder nicht importierte externe Bestand semantisch geprüft wurde. Gleiche Scaffold-Unterbäume belegen nur Gleichheit dieses Unterbaums, nicht der ganzen Runtime. Ein zusätzlicher historischer Frostbite-v5-Unterbaum unterscheidet sich lediglich in `MANUAL_PROVENANCE.json`; dieselbe Datei ist im vorhandenen Worktree lokal geändert und bleibt unberührt.

## Familien und notwendige Trennung

| Bestand | Tragender Unterschied | Gemeinsames Portierungsziel | Erhaltene Varianten / Grenzen |
|---|---|---|---|
| v1 / v2 | Minimaler evaluate/probe-Broker; opake Ereignischeckpoints; v2 repariert CLI/Isolation | Autonomer Controller + minimales Capabilityprofil | Dichte/wählbare Checkpointfenster; Frostbite-Kurzbudget als Rezept mit wirksamer Durchsetzung |
| v3 / v3.0.1 / v3.0.2 | Programmierbare Sessions, Clone/Replay/History; danach asynchrone Evaluation | Session-/Checkpoint-/Historymodule, gemeinsamer Jobscheduler | Policygedächtnis/RNG und Budgetkonto erhalten; MsPacman-Sensor ist Spieladapter |
| v4 / frühes v4.1 | Predictions, MODEL/FRONTIERS, Model-/Promotionfolds, STOP-Gates | Capabilityprofil für Systemidentifikation und Abschlussgates | Frühes v4.1 ist STOP-Reparatur mit anderem Budget, nicht spätes Instrumentprofil |
| Instrumentiertes v4.1 | find_state, run_contract, Vergleiche, Policy-Bundles | Gemeinsame Instrumente und Bundle-Evaluator | Wiederverwendbarer 24er-Pool und eingefrorene Spielzweige mit geschützten Folds separat |
| v4.1.2 / 20M | Ausführbare Repairfälle und Alternativranking | Repair-Capability auf Instrumentprofil | 20M/Finalhorizont als Rezept; Seaquest/KingKong/DonkeyKong als Adapter |
| v4.1.3 | Coverage, erklärbare Caseauswahlheuristik | Eigenes Discovery-Modul | Formel und Gruppendiskont erhalten; kein belegter allgemeiner Informationsgewinn |
| v4.1.4 | Aktive Hypothesen-/Disagreementtests | Hypothesenmodul auf Repair/Instrumenten | Kein Superset von v4.1.3; Historyskalierung separat; historische Parent-/Fallbackregeln nur Kompatibilitätsbestand |
| v4.2 | Ursprünglicher v4-Vertrag mit sticky0 | v4-Profil mit anderer Dynamikkonfiguration | Keine still übernommene v4.1.x-Instrument-/Repair-/Bundle-API |
| v5 / v5.1 / v5.1.2 | Natural-control, 0–30 NOOP-Entscheidungen, andere Seedabbildung und Natural-only-Aggregate | Environment-/Scoringprofil + v4-Capabilities | 100/20 Finals, sparsame Folds, historische kumulative Budgets explizit erhalten |
| v5.2 | Capability Search ohne Modelpflicht; Discoverypool plus Promotionpanel | Eigenes autonomes Profil auf gemeinsamen Modulen | Vereinfachter Abschluss und Natural-only-Auswertung, keine erzwungenen Forschungsdateien |
| A / A2 / A3 | Paketablation, danach lesende History, danach sticky0 | Reduzierte Capabilityprofile auf autonomem Controller | Zugriff brokerseitig erzwingen; keine Gleichsetzung mit einer isolierten Einzelfaktorablation |
| A3.1 / A3.2 | A3.1: 20M; A3.2: isolierter Codex-Startkontext direkt auf A3 | Budgetrezept versus Backend-/Kontextprofil | A3.2 erbt **nicht** A3.1-20M; CLI-/Katalogpins separat |
| Foundation und Betriebszweige | Durability, begrenzte Speicherung, Abrechnung, Rawreturn, Sessions, Telemetrie | Gemeinsame Ausführung, Speicher und Evaluation | Opt-in-Komponenten und begrenzte Qualifikation sind keine automatisch integrierte Gesamtplattform |
| Pi | Eigener SDK-/Ereignisadapter | Separates Learner-Backend | Komponenten-/Attemptbelege vorhanden; kein vollständiger Serienpass belegt |
| OpenCode Translation / Native | Shelltransport versus native Publictools und Kontextprojektion | OpenCode-Backend mit klarer Toolgrenze | Transport von Methodenprofil trennen; full/compact bleibt ausdrückliche Variante |
| OpenCode Reimagined / Journal | Brokerseitiges Journal, exakte Kandidatenbindung | Journal-Capability/Submissionprofil | Mehr als eine Transportänderung; Recovery bleibt Betriebsfunktion |
| Kontrollierte S/B/R, C4, S/R-K4 | Externe Generierung, Feedbackprojektion und Kandidatenauswahl | Kontrollierter Searchcontroller | F8/C4/K4, Budgets und Best-of-K-Regeln einzeln; keine Gleichsetzung mit autonomer Submission |
| Autonom Blind/Scalar/Trajectory | Unterschiedlicher erlaubter Informationszugriff | Brokerprojektion auf autonomem Controller | Heutige fünf Paperprofile sind nur bereits zusammengeführte Teilmenge |
| O13/O14/O20, Pongdiagnosen, Spielreparaturstudien | Gezielte Diagnosen, Controller und Qualifikationsbelege | Diagnosetests bzw. wiederverwendbare Hilfskomponenten | Keine zusätzlichen produktiven Scaffold-Familien; Pong in Foundation weiterhin nicht regulär startbar |
| Speicher/Abschluss | Zentrale Ownership, Archivierung, JSON-Kompression | Gemeinsamer Run-Lebenszyklus | Wissenschaftlicher Abschluss aus Broker/Supervisor; automatische Archivierungsbereitschaft getrennt und noch offen; Forkguard nicht übernehmen |

Die vorhandenen Quelldateien bleiben vorerst an ihren Pfaden: insbesondere `research/jaxatari/scaffolds/common/`, `template/`, `games/`, `opencode_integration/` sowie die kontrollierte Suche unter `research/jaxatari/studies/feedback-pilot-v1/`. Zielmodule sind Verantwortlichkeiten; die Matrix verlangt noch keinen Umzug nach `src/harness/`.

## Spielbindungen und historische Pins

Spielzweige sind **nicht pauschal Konfiguration**. Asterix, MsPacman, Seaquest, KingKong und DonkeyKong enthalten Sensor-, Aktions- oder Exportänderungen. KingKong hat beispielsweise eine andere native Aktionsabbildung als DonkeyKong. Manuals, Schema und Startbudgets lassen sich konfigurieren; Projektor-/Sensorcode braucht echte Adapter. Die vollständige Zuordnung der 61 klassischen Branches einschließlich Frostbite, Kangaroo, Montezuma und Pong steht in CLASSIC und MATRIX.json.

Für die Portierung haben konkrete Quellenpins Vorrang vor Familiennamen:

- Seaquest v4.1.2 `a4b2f672` und v4.1.3 `1b7075d1` verwendeten geschützte Folds; heutige Spielbranchspitzen enthalten einen wiederverwendbaren Pool.
- Spätere gemeinsame Branches besitzen für sticky0-Kangaroo Final `[0]`; zahlreiche eingefrorene Quellen haben diese Ausnahme nicht. `[0]` ist kein frischer 20-Seed-Holdout. Eine Vereinheitlichung wäre eine Vertragsänderung.
- A3 `570687ae`, A3.1 `0e047151` und A3.2 `c51f7adf` sind ebenfalls vor späteren Änderungen aufgezeichnet. A3.2 enthält zusätzlich unterschiedliche CLI-Qualifikationsstände.
- `jaxatari-scaffold-v4.1-ocatari` ist eine **JAXAtari**-Implementierung mit übernommenen Werkzeugideen. Die echten OCAtari-v0-/Empty-/KingKong-/DonkeyKong-Implementierungen sind Nachbarbestände mit anderem Backend.

Die zwölf zusätzlichen explizit geprüften Runpins stehen in den Detailmatrizen. Alle 50 Katalogpins sind im Referenzindex erfasst. Historische Ergebnisse werden weder umgeschrieben noch durch ein neues vereinheitlichtes Profil rückwirkend umetikettiert.

## Umsetzungsreihenfolge und Abnahme

1. **Gemeinsame Schnittstellen festlegen:** aufgelöstes Rezept, Environment-/Policyvertrag, Capabilitygrenze, Controller, Backend, Auswahl/Finalevaluation, Run-Lebenszyklus. Bestehende zentrale `.runs`-Auflösung verwenden. Keine allgemeine Freigabe aller Kombinationen; zunächst benannte gültige Profile.
2. **Gemeinsamen Kern mit breiter Gegenprobe herstellen:** minimale A-/v1-Familie und reichhaltige v3/v4.1.2-Familie als unterschiedliche erste Verbraucher. So bestimmt nicht ausschließlich der aktuelle Paperpfad die Architektur. Alte Action-/Fold-/Budgetregeln müssen ausdrückbar sein.
3. **Klassische Profile vervollständigen:** v4, v4.1-Varianten, Discovery/Hypothesen, v4.2 und Natural-control/v5.2; Spieladapter und tatsächliche Runpin-Ausnahmen. Budget-/Promptvarianten als Rezepte, technische Fähigkeiten als Module.
4. **Backends und weitere Controller einbinden:** Codex, OpenCode, vorhandener Pi-Adapter sowie Journal, kontrollierte Suche und Informationsprofile. Bereits konsolidierte Paperkomponenten wiederverwenden, aber gegen die gemeinsamen Verträge prüfen.
5. **Portierung abnehmen und Routing gesammelt umstellen:** je Familie öffentliche Schnittstelle, erlaubte/verbotene Fähigkeiten, dynamischer Spielvertrag, Budget, Auswahl und Resultate prüfen. Danach erst alte produktive Einstiegspfade ablösen. Historische Quellen bleiben lesbar.

Eine Zeile ist erst portiert, wenn ihr Zielmodul implementiert ist, die betreffende Profilkombination startbar ist und gezielte Vergleichsprüfungen gegen den Quellenpin bestehen. Zuerst deterministische Contract-/Replay-/Fixtureprüfungen; danach repräsentative kurze End-to-End-Prüfungen pro tatsächlich unterschiedlichem Controller/Backend. Neue große Lernserien sind keine Voraussetzung für bloße Codeäquivalenz. Bitidentische Modellantworten oder verbesserte Scores sind kein Portierungskriterium. Abweichungen werden als neue Profilversion dokumentiert, nicht still korrigiert.

**Resume bleibt interne Fehlerbehandlung.** Neue Lernzeit für abgeschlossene Runs und neue Fortsetzungszweige sind nicht im aktuellen Umsetzungsscope. Historische Continuationverträge bleiben in der Matrix, damit ihre Resultate korrekt verstanden werden; daraus folgt kein Auftrag, ihre gesamte alte Startmechanik neu zu bauen. Eine vollständige JAXAtari-Portierung meint hier alle methodischen Fähigkeiten und relevanten Auswertungsverträge, nicht Wiederbelebung jeder historischen Betriebsroutine.

## Archivgrenze und verbleibende Arbeit

Originale Foundries (`consolidation/canonical-foundry-2026-09-07`, `source/seaquest-framework/*`, `source/asterix/*` und zugehörige Run-/Validierungszweige), echte OCAtari-Linien, Dashboard, Publikations- und Transferartefakte sind im Referenzindex abgegrenzt. Ein separates Archivrepository ist für diese Nachbarbestände eine Option, noch keine beschlossene Migration. Schwierige **JAXAtari**-Verträge werden nicht allein wegen ihres Aufwands ausgesondert; ein Kompatibilitätsadapter ist zunächst vorzuziehen.

Die Matrix schließt die Bestandsaufnahme ab, nicht die Implementierung. Offen sind die konkreten gemeinsamen Interfaces, Modulzuschnitt im Code und die Portierungsprüfungen. Nicht erneut offen sind: zentrale Runablage, Worktrees nur für Entwicklung, Paperverfahren ohne Vorrang und Resume ohne Methodenstatus. Es wurden keine Runs gestartet, Seeds reserviert, Runtimequellen geändert oder historischen Daten verschoben.

## Dokumentprüfung

Alle 340 unterschiedlichen Commit-/Dateiquellen der Bestandszeilen sind lokal vorhanden. Die 93 Portierungszuordnungen und 154 Branchzuordnungen sind vollständig; relative Dokumentlinks und JSON-Dateien wurden geprüft. Von 506 Refs stimmen 441 mit einem zugeordneten Commit überein, 23 nur im Scaffold-Unterbaum; 38 enthalten keinen Scaffold-Unterbaum und vier verweisen auf denselben provenance-only Frostbite-Snapshot. Alle bestehenden Einträge des Verbrauchsledgers bleiben inhaltlich unverändert. Keine Runtime-Tests für diese reine Dokumentationsänderung ausgeführt.
