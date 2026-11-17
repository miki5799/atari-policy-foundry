# Abgleich der offenen Harness und Scaffold Punkte

Stand: 14. Oktober 2026. **4 erledigt, 12 teilweise erledigt, 11 offen.**

Die fehlenden Finals sind vorhanden. Die vordringliche Arbeit liegt jetzt in Startfähigkeit und Ergebnisverträgen: A2 nutzt einen fehlenden CLI-Pfad; A3.2 verlangt CLI 0.160.0, während der konfigurierte Hostpfad codex-cli 0.162.0-alpha.17.2 liefert. Die vier Baseline-Heads stehen unverändert auf den Commits des Konsistenzaudits vom 7. Oktober.

Der Abgleich bezieht sich auf die 27 Einträge des Chatinventars vom 13. Oktober. Erledigt bezeichnet jeweils den genannten Berichts-, Vertrags- oder Ergebnisumfang. Teilweise bezeichnet vorhandene Umsetzung mit einem konkreten verbleibenden Punkt. Neue Experimente wurden nicht ausgeführt.

| Punkt | Status | Aktueller Befund |
|---|---|---|
| O01 · Unabhängige Discovery-Wiederholungen | Teilweise | Mehrere Replikationen vorhanden, kein ausgewogener Methodenvergleich. |
| O02 · Journal, Kontextprojektion und Stoppregeln ablatieren | Offen | Journal-, Projektions- und Stoppkomponenten sind weiterhin vermischt. |
| O03 · Aktions- und Vergleichsprotokolle angleichen | Teilweise | Protokolle dokumentiert, für einen kausalen Vergleich noch nicht angeglichen. |
| O04 · Lernbudget und Finalhorizont getrennt bewerten | Erledigt | Lernbudget und Finalhorizont werden im veröffentlichten Bericht getrennt. |
| O05 · Fortschritt statt Dokumentmenge messen | Erledigt | Dokumentmenge wird nicht als Leistungsbeleg verwendet. |
| O06 · Abbrüche und Ergebnisaggregation unterscheiden | Teilweise | Rohdaten und Publikation unterscheiden Zensierung; generische Baseline-Aggregation bleibt irreführend. |
| O07 · Wirksame Seedvariation empirisch belegen | Offen | Seedwirkung ist nicht systematisch mit identischen Aktionen nachgewiesen. |
| O08 · Policy gegen Aktionsreplay vergleichen | Offen | Policy und festes Aktionsreplay wurden nicht unter variierenden Starts kontrolliert verglichen. |
| O09 · Deterministische Panels richtig interpretieren | Teilweise | Deterministische Finals korrekt eingeordnet; Trainings-Folds bleiben unverändert. |
| O10 · Historyquote beim größeren Framebudget prüfen | Offen | 512-MiB-Limit bei A3.1/20M weiterhin unverändert. |
| O11 · Startpfad und Freeze-Metadaten korrigieren | Offen | A2-Startpfad und History-Freeze-Vertrag sind weiterhin falsch. |
| O12 · Fehlanreiz zum absichtlichen Sterben beheben | Offen | Kein belegter Fix des Montezuma-Fehlanreizes zum absichtlichen Sterben. |
| O13 · Wiederverwendbare Skills und längere Planung | Teilweise | Fähigkeitsportfolio unterstützt, Nutzen längerer Planung unbewiesen. |
| O14 · Seaquest: vertikal bewegte Haie | Offen | Vertikale Haie bleiben für die untersuchte Seaquest-Policy eine dokumentierte Grenze. |
| O15 · Äquivalenten Pi-Adapter entwickeln und prüfen | Offen | Pi ist installiert, ein äquivalenter Forschungsadapter fehlt. |
| O16 · Pi-Architekturbefunde aktualisieren | Offen | Architekturreview für die installierte Pi-Version fehlt. |
| O17 · Budgetcheckpoint und Isolation vervollständigen | Teilweise | Isolation und harte Budgetkontrolle existieren; gemeinsamer Pause-/Resume-Checkpoint fehlt. |
| O18 · Request-, Retry- und Compaction-Telemetrie | Teilweise | CLI-Ereignisse und Tokens vorhanden, Request-/Retry-/Compaction-Evidenz unvollständig. |
| O19 · A3.1-Flags: spätere Lösung berücksichtigen | Teilweise | A3.2-Kontextbereinigung umgesetzt, auf dem heutigen Host nicht startfähig. |
| O20 · Produktive Startrequests nachweisen | Teilweise | Produktive Launch-Evidenz vorhanden; vollständiger effektiver Folgekontext unbewiesen. |
| O21 · Verbleibende Anweisungsquellen getrennt behandeln | Erledigt | Allgemeine Anweisungen, Tools und Umgebung bleiben getrennte Quellen. |
| O22 · Docs-Ausgaben begrenzen und wiederverwenden | Teilweise | Persönlicher Docs-Skill begrenzt Referenzlektüre; Ausgabefilter nicht belegt. |
| O23 · Finals der gestarteten 20M-Runs nachtragen | Erledigt | Die drei fehlenden 20M-Finals sind abgeschlossen und archiviert. |
| O24 · Weitere Spielanbindungen und Runs | Teilweise | Pong vorbereitet; Asterix fehlt in der aktuellen Bindungsfamilie. |
| O25 · A3.2-Runumfang klären und Finals erfassen | Teilweise | Alle sechs A3.2-Finals vorhanden; ursprüngliche Umfangsfrage bleibt eine Planungsentscheidung. |
| O26 · Literaturhöchstwerte absichern | Offen | Kein abgesicherter weltweiter Rekordanspruch. |
| O27 · Finale Spielauswahl begründen | Offen | Sechs Spiele als explorativer Kohort, keine finale wissenschaftliche Shortlist. |

## Empfohlene Reihenfolge

1. **Startfähigkeit und Ergebnisverträge reparieren** (O11, O19, O20, O06): Versionierte Wartungsänderungen auf passenden Implementierungsbranches: Preflight vor Reservierung, qualifizierte CLI/Katalogbindung, vollständiger Informationsvertrag und getrennte Abschluss-/Horizontstatus.
2. **Aus vorhandenen Daten belastbare Messung aufbauen** (O18, O10, O09): Einheitlicher Ereignisvertrag, History-/Budgetauswertung vorhandener Runs und explizite deterministische Fold-Grenzen.
3. **Einen kontrollierten Vergleich vorbereiten** (O01, O02, O03, O07, O08, O25, O27): Eine Intervention, gleiche Spiel-/Sensor-/Start-/Budget-/Finalbedingungen, begründete unabhängige Learnerzahl und vorab deklarierte Startvariation.
4. **Gezielte Erweiterungen danach entscheiden** (O12, O13, O14, O15, O16, O22, O24, O26): Policy-/Planungsreparaturen, Pi-Adapter, weitere Spiele und Rekordrecherche nach Nutzen und passendem Evidenzvertrag auswählen.

## Bereits vorhandene Ergebnisse

Die drei 20M-Ergänzungen haben je 20 natürliche Finals: Ms. Pac-Man Mean 5.759,5; Donkey Kong 56.900; King Kong 1.332,5. Für alle drei stimmen aktueller lokaler Abschlussstatus, Mittelwert, natürliche Episodenanzahl und eingefrorener Policyhash mit dem Katalog überein.

Alle sechs A3.2-Wiederholungen sind ebenfalls abgeschlossen, je 20 natürliche Finals. Donkey-Kong-Means: 103.600 / 261.700 / 115.500; King-Kong-Means: 1.666,25 / 1.378,75 / 1.386,25. Keine beste Replikation wird ausgewählt. Die gleiche Rohdaten-/Hashprüfung stimmt für alle sechs.

Diese Learner-Replikationen erlauben Aussagen über den beobachteten Suchverlauf. Sie schließen den kontrollierten Methodenvergleich nicht ab: A3.2 hat 1M Lernframes und 800K Finalframes als Obergrenzen, v4.1.2-20M 20M/20M. Gleich benannte Seedpanels ersetzen keine unterschiedliche Startdynamik.

## Details und Belege

### O01 Unabhängige Discovery-Wiederholungen

**Teilweise:** A3.2 hat je drei unabhängige Donkey-Kong- und King-Kong-Learner. Im sechs Spiele umfassenden v4.1.2-20M-Kohort steht weiterhin ein Learner pro Spiel. Die drei A3.2-Werte sind keine Replikation beider Vergleichsarme.

Nächster Schritt: Pro Arm mehrere frische Learner unter gleichen Bedingungen planen; bestehende Replikationen vollständig einbeziehen.

Belege: `main:results/context/README.md`; `main:results/README.md`.

### O02 Journal, Kontextprojektion und Stoppregeln ablatieren

**Offen:** Die OpenCode-Piloten variieren mehrere Komponenten und enthalten einen Learner pro Arm. Das Journal wurde tatsächlich genutzt; sein eigener Leistungsbeitrag ist nicht isoliert.

Nächster Schritt: Zuerst eine einzelne Intervention auswählen und ihr Kontrollarm samt Replikationsplan festlegen.

Belege: `main:research/jaxatari/coordination/opencode-three-arm-20260912/INTERPRETATION.md`.

### O03 Aktions- und Vergleichsprotokolle angleichen

**Teilweise:** Aktuelle Tabellen nennen Modelle, Sticky Actions, Lernbudget und Finalhorizont. A3.2 erlaubt 1M Lernframes und 800K Finalframes, v4.1.2-20M 20M/20M. Alte A2-v4-Vergleiche enthalten zusätzlich Sticky-Unterschiede.

Nächster Schritt: Gleiche Dynamik, Sensoren, Budget, Finalhorizont und Auswahlregeln im Vergleichsvertrag festschreiben.

Belege: `main:results/README.md`; `main:results/context/README.md`; `main:research/jaxatari/analyses/baseline-consistency-20261007/RESULT.md`.

### O04 Lernbudget und Finalhorizont getrennt bewerten

**Erledigt:** Die Ergebnisübersicht zeigt konfigurierte Obergrenzen und tatsächlich verbrauchte Lernframes; der A3.2-Kontext nennt den abweichenden Finalhorizont und untersagt daraus eine kausale Rangfolge. Dies erledigt die Berichtsregel, nicht einen Budgetwirkungsversuch.

Nächster Schritt: Diese Darstellung bei künftigen Vergleichen beibehalten.

Belege: `main:results/README.md`; `main:results/context/README.md`.

### O05 Fortschritt statt Dokumentmenge messen

**Erledigt:** v5.2 erklärt Dokumentations-, Hypothesen- und Validierungsanzahlen ausdrücklich nicht zu Erfolgskriterien und bevorzugt neue Spielphasen/Fähigkeiten. Veröffentlichte Ergebnisse verwenden Returns, tatsächliche Frames und Episodenenden; Learnernotizen bleiben unvalidierte Artefakte.

Nächster Schritt: Return, Fortschritt und Abschluss getrennt berichten; keine Erfolgsbehauptung aus Pflichtdateien ableiten.

Belege: `jaxatari-scaffold-v5.2:research/jaxatari/scaffolds/template/RUN.md`; `main:results/README.md`.

### O06 Abbrüche und Ergebnisaggregation unterscheiden

**Teilweise:** A2/A3/A3.1/A3.2 stehen unverändert auf den im Konsistenzaudit geprüften Commits. Der Broker bezeichnet Guard-Episoden weiterhin als completed, der Supervisor aggregiert deren Returns. Natürliche Teilmengen und Ausfälle sind separat vorhanden; die Publikation erhält diese Grenzen.

Nächster Schritt: Technischen Abschluss, natürliche Enden, Horizonte, Betriebsfehler und Reportingfehler in neuen Metadaten ausdrücklich trennen.

Belege: `main:research/jaxatari/analyses/baseline-consistency-20261007/RESULT.md`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/supervisor.py`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/broker.py`; `main:results/README.md`.

### O07 Wirksame Seedvariation empirisch belegen

**Offen:** Codebefunde und deterministische Kangaroo-Identität liegen vor. Ein spielübergreifender, versionierter Test gleicher Aktionsfolgen mit ausgewiesenen Trajektoriendifferenzen wurde im geprüften Bestand nicht gefunden.

Nächster Schritt: Kleine vorab budgetierte Mehrseed-Prüfung nach Protokollfestlegung vorbereiten.

Belege: `main:research/jaxatari/analyses/kangaroo-final-seed-policy-20261005/RESULT.md`; `main:research/jaxatari/analyses/baseline-consistency-20261007/RESULT.md`; `main:results/README.md`.

### O08 Policy gegen Aktionsreplay vergleichen

**Offen:** Clone-Replay und Simulator-Fidelity-Diagnosen sind vorhanden, beantworten aber diese Robustheitsfrage nicht. Kein entsprechender Vergleichsdatensatz im geprüften Bestand.

Nächster Schritt: Nach bestätigter Startvariation Policy und Replay mit derselben Eingangssequenz und klarer Framegrenze vergleichen.

Belege: `main:research/jaxatari/analyses/kangaroo-final-seed-policy-20261005/RESULT.md`; `main:results/README.md`.

### O09 Deterministische Panels richtig interpretieren

**Teilweise:** Neun kanonische Fixed-start/Sticky0-Kangaroo-Scaffolds verwenden einen Finalseed. Ergebnisse nennen Reproduktion und retrospektive Reduktion. A3.x behält dennoch A/B-Folds mit seedidentischen Starts; Donkey-Kong-Finals werden ebenfalls nicht zu unabhängigen Lernreplikaten.

Nächster Schritt: Fold-Interpretation und gegebenenfalls ein eigenes deterministisches Trainingsprotokoll korrigieren; historische Panels erhalten.

Belege: `main:research/jaxatari/analyses/kangaroo-final-seed-policy-20261005/RESULT.md`; `main:research/jaxatari/analyses/baseline-consistency-20261007/RESULT.md`; `main:results/README.md`.

### O10 Historyquote beim größeren Framebudget prüfen

**Offen:** Der aktuelle A3.1-Code begründet 512 MiB weiterhin anhand von 1M Lernframes. Der Speicher-Reaudit betrifft Dateiblöcke/Kompression, belegt aber keine vollständige praktische Nutzbarkeit dieses 20M-Vertrags.

Nächster Schritt: Vorhandene History-/Budgetdaten zuerst auswerten; erst dann eine versionierte Kapazitätsänderung oder Auslagerung entwerfen.

Belege: `jaxatari-baseline-A3.1:research/jaxatari/scaffolds/common/experiments.py`; `main:research/jaxatari/analyses/baseline-consistency-20261007/RESULT.md`.

### O11 Startpfad und Freeze-Metadaten korrigieren

**Offen:** Der A2-Default zeigt auf eine heute fehlende CLI-Datei. A3.x nutzt den vorhandenen Pfad. Alle vier Baseline-Heads sind unverändert; die Freeze-Zeile behauptet weiterhin reset/step/evaluate only und unterschlägt die öffentliche History.

Nächster Schritt: Versionierte Wartungsrevision: CLI-Pfad/Version vor Reservierung prüfen und neue Freeze-Verträge um History ergänzen.

Belege: `jaxatari-baseline-A2:research/jaxatari/scaffolds/prepare.py`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/supervisor.py`; `main:research/jaxatari/analyses/baseline-consistency-20261007/RESULT.md`.

### O12 Fehlanreiz zum absichtlichen Sterben beheben

**Offen:** Das erhaltene v5.1-Scoring priorisiert natürliche vollständige Episodenreturns. v5.2 ändert den Arbeitsauftrag, liefert aber keinen eigenständigen, dokumentierten Nachweis einer Reparatur dieses Fehlanreizes.

Nächster Schritt: Bewertungsziel und Definition von Spielfortschritt für einen künftigen Vertrag klären; alte Scores erhalten.

Belege: `montezuma-v5.1:research/jaxatari/scaffolds/common/supervisor.py`; `jaxatari-scaffold-v5.2:research/jaxatari/scaffolds/template/RUN.md`.

### O13 Wiederverwendbare Skills und längere Planung

**Teilweise:** v4.1.4 ermöglicht ausführbare Hypothesenfälle und das Bewahren eigener Driver. Die Anleitung sagt ausdrücklich, dass das Portfolio nicht automatisch gelernt oder komponiert wird. v5.2 erlaubt leichte wiederverwendbare Steuerung.

Nächster Schritt: Konkrete Kompositions-/Planungsfrage erst nach kontrollierter Vergleichsbasis auswählen.

Belege: `jaxatari-scaffold-v4.1.4:research/jaxatari/scaffolds/V4_1_4.md`; `jaxatari-scaffold-v5.2:research/jaxatari/scaffolds/template/RUN.md`.

### O14 Seaquest: vertikal bewegte Haie

**Offen:** Die gespeicherte Analyse nennt die vertikale Hai-Bewegung im finalen v4.1.2-Modell ungelöst. Neuere Seaquest-Runs existieren; ihre Scores sind kein spezifischer Nachweis einer Reparatur dieses Verhaltens.

Nächster Schritt: Vorhandene neuere Policies/Traces gezielt darauf prüfen, bevor eine Policy-Reparatur beauftragt wird.

Belege: `main:research/jaxatari/analyses/seaquest-sol-policies-20261001/findings.json`; `main:results/README.md`.

### O15 Äquivalenten Pi-Adapter entwickeln und prüfen

**Offen:** Lokale Pi-Version 1.0.2 bestätigt. Die vorhandene Bewertung ist ein Adaptervorschlag; im geprüften Forschungsquellbestand kein implementierter Pi-Adapter oder Pi-Learnervergleich.

Nächster Schritt: Pi erst nach gemeinsamem Budget-/Evidenzvertrag als austauschbaren Adapter entwickeln.

Belege: `main:research/jaxatari/coordination/pi-review-20260913/ASSESSMENT.md`.

### O16 Pi-Architekturbefunde aktualisieren

**Offen:** Die erhaltenen Quellenreviews gelten für Pi 0.85.1; die lokale Installation meldet 1.0.2. Installation ist keine Revalidierung von Lifecycle, Session-API oder Defaultaufrufen.

Nächster Schritt: Bei Adapterentscheidung die konkret installierte Version pinnen und die relevanten API-/Abbruchpfade erneut prüfen.

Belege: `main:research/jaxatari/coordination/pi-review-20260913/ASSESSMENT.md`; `main:research/harness-analysis/2026-09-14/README.md`.

### O17 Budgetcheckpoint und Isolation vervollständigen

**Teilweise:** Aktuelle Supervisoren prüfen Sandbox/Runtime und schreiben Budget-/Freeze-Evidenz. Sie verwenden weiterhin absolute Fristen und bieten keinen atomaren Checkpoint von Learner, Broker, Foldverbrauch und Restbudget.

Nächster Schritt: Eine gemeinsame Zustandsmaschine nur dann implementieren, wenn echte Pause/Resume-Fähigkeit benötigt wird; Fehler zwischen Toolabschluss und Persistenz abdecken.

Belege: `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/supervisor.py`; `jaxatari-scaffold-v4.1.4:research/jaxatari/scaffolds/common/supervisor.py`; `main:research/jaxatari/coordination/pi-review-20260913/ASSESSMENT.md`.

### O18 Request-, Retry- und Compaction-Telemetrie

**Teilweise:** Zwei aktuelle abgeschlossene Runs enthalten komprimierte native CLI-Ereignisse und Turn-Usage. Das sind keine vollständigen effektiven Providerrequests; einheitliche Request-, Retry- und Compaction-Telemetrie ist im geprüften Supervisor nicht umgesetzt.

Nächster Schritt: Einheitliche, nicht geheime Request-/Tool-/Retry-/Compaction-IDs und Budgetbezüge festlegen; zuerst ohne Gameplay qualifizieren.

Belege: `jaxatari-scaffold-v4.1.4:research/jaxatari/scaffolds/common/supervisor.py`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/supervisor.py`; `main:research/harness-analysis/2026-09-14/README.md`.

### O19 A3.1-Flags: spätere Lösung berücksichtigen

**Teilweise:** Frischer privater Home, Skillabschaltung und gepinnter Katalog lösen die alte Diagnose für CLI 0.160.0. Der konfigurierte Hostpfad meldet heute 0.162.0-alpha.17.2; der aktuelle A3.2-Versionscheck verwirft diesen Start. Historische Nachweise bleiben gültig.

Nächster Schritt: Entweder die qualifizierte CLI bereitstellen oder eine neue CLI-/Katalogrevision samt Requestprüfung vorbereiten.

Belege: `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/learner_context.py`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/BASELINE_A3_2.md`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/baseline_a3_2_checks/RESULT.md`.

### O20 Produktive Startrequests nachweisen

**Teilweise:** Abgeschlossene A3.2-Runs bewahren Launcher/Context/Sandbox-Belege. Die First-request-Captures endeten vor Inferenz; Requests nach Capsule-Lektüre wurden nicht erfasst. Beim Upgrade auf 0.160.0 wurde Sol5.6 nicht erneut qualifiziert. Die nun installierte CLI braucht eigene Prüfung.

Nächster Schritt: In einer neuen Revision den tatsächlich verwendeten Launchpfad und Kontext nach Dokumentlektüre prüfen; Zeichen und Tokens getrennt messen.

Belege: `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/learner_context.py`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/BASELINE_A3_2.md`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/baseline_a3_2_checks/RESULT.md`.

### O21 Verbleibende Anweisungsquellen getrennt behandeln

**Erledigt:** A3.2 dokumentiert den alleinigen Katalogeingriff multi_agent_version=null. model_instructions_file wird nicht überschrieben; allgemeine Instruktionen bleiben unverändert, während privater Home und Launcher separat beschrieben werden. Das ist eine erfüllte Dokumentations-/Vertragsregel.

Nächster Schritt: Diese Trennung bei einer CLI-Aktualisierung erneut belegen.

Belege: `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/common/learner_context.py`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/BASELINE_A3_2.md`; `jaxatari-baseline-A3.2:research/jaxatari/scaffolds/baseline_a3_2_checks/RESULT.md`.

### O22 Docs-Ausgaben begrenzen und wiederverwenden

**Teilweise:** Der heute installierte Skill verlangt knappe Suchanfragen und höchstens eine primäre Skill-Referenz. Eine versionierte Foundry-Integration mit begrenzten Such-/Fetch-Ausgaben und Wiederverwendung bereits gelesener Quellen ist nicht dokumentiert.

Nächster Schritt: Ausgabebegrenzung und Quellenwiederverwendung konkret implementieren, wenn der persönliche Docs-Arbeitsablauf weiter optimiert werden soll.

Belege: `lokal:/Users/mikaelhailu/.codex/skills/.system/openai-docs/SKILL.md`.

### O23 Finals der gestarteten 20M-Runs nachtragen

**Erledigt:** Ms. Pac-Man: Mean 5759.5; Donkey Kong: 56900; King Kong: 1332.5. Je 20 natürliche Finals. Die aktuellen lokalen Rohresultate stimmen mit dem veröffentlichten Katalog bei Mittelwert, Episodenanzahl und Abschlussstatus überein.

Nächster Schritt: Nicht neu starten; vorhandene Artefakte in weitere Vergleiche einbeziehen.

Belege: `main:results/README.md`.

### O24 Weitere Spielanbindungen und Runs

**Teilweise:** Pong ist im v4.1.2-/20M-Exporter enthalten, aber kein entsprechender abgeschlossener Run im zentralen Katalog. Asterix fehlt im überprüften v4.1.2-20M-Exporter; ältere Asterix-Befunde sind kein neuer Adapter.

Nächster Schritt: Spielabdeckung erst nach begründeter Auswahl erweitern; keinen Start aus diesem Audit ableiten.

Belege: `v412-20m-three-bindings-20261007:research/jaxatari/scaffolds/prepare.py`; `main:results/README.md`.

### O25 A3.2-Runumfang klären und Finals erfassen

**Teilweise:** Drei Donkey-Kong- und drei King-Kong-Runs sind vollständig erhalten, je 20 natürliche Finals. Donkey-Kong-Means: 103600 / 261700 / 115500; King-Kong-Means: 1666.25 / 1378.75 / 1386.25. Das Repository begründet keinen allgemein ausreichenden Stichprobenumfang und beantwortet keine ursprüngliche Nutzerabsicht.

Nächster Schritt: Bestehende sechs Runs auswerten; den Umfang künftiger Wiederholungen im Vergleichsplan begründen.

Belege: `main:results/context/README.md`; `main:results/README.md`.

### O26 Literaturhöchstwerte absichern

**Offen:** Die vorhandene Literatursammlung enthält Paperwerte mit Quellen-/Protokollunterschieden. Die aktuelle Publikation verwendet ausdrücklich kein externes Leaderboard; eine vollständige aktuelle Einzelspielrekordprüfung ist kein abgeschlossenes Repository-Ergebnis.

Nächster Schritt: Erst nach festem Evaluationsvertrag aktuelle Primärquellen und deren Protokolle systematisch ergänzen.

Belege: `main:research/atari-paper-scores-20260928/README.md`; `main:results/README.md`.

### O27 Finale Spielauswahl begründen

**Offen:** Die aktuelle Auswahl ist ein datierter Supervisor-Review-Kohort. Gleiches Trainingsbudget, reale Startvariation und ALE/JAX-Mechanikparität sind nicht insgesamt belegt; daraus folgt keine abschließende Spielauswahl.

Nächster Schritt: Auswahlkriterien mit Variation, Adapterreife, Mechanikgrenzen und gemeinsamem Budget festlegen.

Belege: `main:results/README.md`; `main:results/context/README.md`.

## Prüfumfang

Dokumentationsbasis: `ca1dfeed123677eed76d692d029772b1b9994531`. [audit.json](audit.json) enthält vollständige Quellcommits, Datei-SHA256, relevante Zeilen, Originalpunktzuordnung und die neun Rohdatenprüfungen. Quellenchecks pinnen die tatsächlichen Branch-Heads separat.

Bestehende unveränderte Tests wurden anhand der datierten Nachweise wiederverwendet. Keine neuen Tests, Modelle, Learner, Atari-Frames, Reservierungen oder Finalpanels. Bestehende Fehler und historische Laufverträge bleiben erhalten. Fehlende Nachweise sind auf den geprüften Bestand begrenzt; tatsächliche Providerrequests nach Capsule-Lektüre und neue CLI-Eigenschaften bleiben offen.
