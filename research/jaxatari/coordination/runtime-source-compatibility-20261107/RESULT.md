# Historische Quellen und tatsächlich notwendige Laufzeitvarianten

Stand: 7. November 2026, lesender statischer Abgleich gegen lokalen main `17f0461bf6010986f1dd2cb87e6f97224187c1df`.

## Urteil

Die Zahl historischer Quellanker überschätzt die Zahl sinnvoll unabhängig zu betreibender Laufzeiten erheblich. Für die JAX-Familien ist im untersuchten Bestand **kein positiver Bedarf an dauerhaft getrennten Framework-Tags belegt**. Die Unterschiede verteilen sich auf Methodenbedingungen, Spielanbindungen, Learnerkontext, Parameter, Fehlerbehebung, Controller-/Evaluationsregeln und organisatorische Zulassungen. Sie lassen sich überwiegend in einen gemeinsamen Kern übernehmen. Das heißt ausdrücklich **nicht**, dass der heutige main bereits alle erhaltenen Experimente vollständig wieder starten kann.

Eine praktische Ausnahme sind **drei echte OCAtari/ALE-Runs aus zwei Quellständen**: ihre native Spielimplementierung und Abhängigkeiten unterscheiden sich fundamental vom JAX-Kern. Ein gemeinsames explizites OCAtari-Laufzeitpaket wäre hier sachlich nachvollziehbar. Zwei Tags allein wegen KingKong versus DonkeyKong sind dadurch noch nicht begründet.

Die Vermutung „ein Teil der Aufteilung war von vornherein unnötig“ lässt sich konkret bestätigen. Die weitergehende Aussage „alle alten Quellen waren direkt austauschbar“ wäre falsch. Einige Forks entfernten tatsächlich Fähigkeiten oder änderten die Spiel-/Informations-/Suchbedingungen. Solche Unterschiede können in einem gemeinsamen Kern als Bedingungen erhalten bleiben, müssen dafür aber sauber migriert werden.

## Abdeckung und Zähleinheiten

- `.runs/index.json`: 230 Datensätze, davon 158 research_run, 36 generation_attempt-Kinder, 19 controlled_search, 13 diagnostic und 4 deleted-Tombstones. Das sind 179 unterschiedliche run_ids, keine 230 unabhängigen Lernverfahren.
- 226 nicht gelöschte Datensätze; 216 Pfade lokal vorhanden. 10 fehlende Pfade sind explizite reservierte/nicht gestartete beziehungsweise supersedierte Suchplanzeilen. Lokale Statusfelder sind historische Exporte, keine aktuelle Prozessfeststellung.
- 44 vollständige **Quellenanker** lassen sich diesen Indexdatensätzen zuordnen. 40 kommen bereits aus dem Indexfeld source_commit, vier weitere ausschließlich aus scaffold_base_commit. Die 44 dürfen nicht als 44 nachgewiesene ausgeführte Python-HEADs bezeichnet werden.
- 11 weitere nicht gelöschte OpenCode-Datensätze haben keinen vollständigen ausführenden Quellcommit. Sieben besitzen lokale Result-/runtime-before-Evidenz, vier r2-Vorbereitungen nicht. Hostadapter und Capsulemetadaten sind erhalten, aber daraus wird hier kein mutmaßlicher Executable-HEAD konstruiert.
- Registry: 199 Einträge. 21 IDs fehlen unter den Index-records; acht davon sind über ursprüngliche Pfade in den 139 technical_packages enthalten. 13 fehlen vollständig im aktuellen Index: vier Paper-Vorbereitungs-/Feasibilitykennungen, drei Viewing/frozen-Noop-Diagnosen, ein Frostbite-Evaluationsrepeat und fünf Mod-transfer-Reservierungen.
- Die vollständige Registry/Index-Union umfasst 200 unterschiedliche IDs, einschließlich gelöschter Indexeinträge. Die Registry-only-Einträge liefern neun zusätzliche vollständige Quellenanker. Die Matrix enthält damit 44 + 9 getrennte Quellenzeilen.
- Bei den Registry-only-Diagnosen ist „reserved“ kein Beweis für Nichtausführung: mehrere abgeschlossene Resultate widersprechen dem alten Reservierungsstatus. Die fünf Mod-transfer-Reservierungen enthalten belegte tatsächliche Ausführung, keine neuen Learnerstarts.

Die 139 technischen Pakete sind auf Abdeckung/Zuordnung geprüft, nicht sämtlich einzeln source-diff-forensisch rekonstruiert. Externe ausgelagerte Payloads wurden nicht heruntergeladen; keine Policies/Logs massenhaft gelesen. Der Bericht erhebt keinen Anspruch, jedes außerhalb dieser lokalen Bestände existierende Experiment zu erfassen.

## Drei unmittelbar nachweisbare Überaufteilungen

1. **Seaquest v4.1.2, identischer vollständiger Scaffoldbaum:** `733065b9fc2ff2f0dc3e7e3522d5ff3147a9a665`, `3582b9697a03cb691d942dfef9653e4c45e300da` und `eba46b133b228bad3a14b2c0640088b802545a12` haben denselben Gitbaum `research/jaxatari/scaffolds` (Baumpräfix `ed4fe4f7`). Betroffen: `jaxatari-seaquest-v412-sol-xhigh-20260915-01` (record-6f027f3d9abd544e), `jaxatari-seaquest-v412-gpt61-sol-xhigh-20261001-01` (record-9cb98962d7fc2ae2), `jaxatari-seaquest-v412-sol-xhigh-20260915-02` (record-d63eea50056347ac). Diese Quellanker rechtfertigten keinen getrennten Scaffold-Ausführungskern.
2. **v4, identischer Common-Kern:** `93f07da968676beb4135bbf48f516796bb200ec7` und `98577979e7df84e2a47184a0d013ef7a005cec17` haben denselben Common-Baum (`e35c18cc`). Unterschiede liegen in Spiel-EXPERIMENT.json und RUN.md. Betroffen sind unter anderem `jaxatari-mspacman-v4-sol-xhigh-20260911-02` und die mit 98577979 als Basis versehenen `jaxatari-mspacman-v4-sol-xhigh-20260908-01`, `jaxatari-frostbite-v4-sol-high-20260908-01`, `jaxatari-mspacman-opencode-integrated-sol-xhigh-20260912-01`. Gemeinsame ausführbare Infrastruktur ist hier unmittelbar belegt; identische Instruktionen oder identische tatsächlich gestartete HEADs für sämtliche Basisanker sind es nicht.
3. **A2, bloß ergänzte Ergebnisnormierung:** `192d70ce9db87576700f854a9c79975e7b6a259a` → `0bc4302190dc52d534def08ad80896dc608d7fec` ändert im Scaffoldkern ausschließlich eine HNS-Referenztabelle in supervisor.py um Seaquest/Kangaroo. Betroffen sind die beiden früheren `jaxatari-{seaquest,kangaroo}-baseline-a2-sol-xhigh-20260923-01` und zwölf Nachfolgerdatensätze am 0bc-Anker. Das ist keine neue Lernumgebung, sondern ein kompatibler Auswertungs-/Startfix.

Gezielter Abgleich von `3df505d55ba827fb0ff406ce35d6badd3af533e5`: Die beiden S/R-Baseline-Reservierungen weisen A2/V3/F2 aus; search_driver.py deklariert K4, 900 Sekunden Generation und 200K Präfinalframes; study_final.py:21–23 setzt F2 und 200K native Frames je Finale. Das entspricht dem heutigen gemeinsamen Suchvertrag. Für diesen Anker ist deshalb Konfigurations-/Datenmigration anzusetzen, kein belegter zusätzlicher methodischer Funktionsport. Die älteren B-/C4-/300s-/F8-Lücken betreffen andere Anker.

Weitere gemeinsame Kernel: `cb583b68`, `5987841a`, `898ed748`, `8d115e34` haben denselben erfassten Common-Python-Fingerprint. Ihre äußeren Controller und Instruktionen unterscheiden sich jedoch wirklich. Dieser Befund begründet gemeinsamen Infrastrukturkern, nicht beliebige Austauschbarkeit der gesamten Study-Programme.

## Was sich tatsächlich unterscheidet

| Gruppe | Reale Differenz | Konsequenz im Zielbild |
|---|---|---|
| A2/A3/A3.1/A3.2 | Sticky Actions, Budget, allgemeiner versus bereinigter Codex-Kontext, Modell/Katalog/CLI | Explizite Lernbedingungen und Backendkonfiguration; keine eigenen Framework-Tags allein dafür. |
| v4/v4.1.2/v4.1.4/v5-Familien | Werkzeuge, öffentliche Information, Instrumente und Reparaturfälle (v4.1.2), zusätzlich explizite Hypothesentools (v4.1.4), Instruktionen, Policy- und Abschlussregeln | Vollständige Methodenkontrakte erhalten. Ein vorhandener Presetname allein beweist keine vollständige Portierung. |
| Foundation/Information | Blind gegenüber Scalar/Trajectory; persistenter Kontext, Journal-/Abschlussregeln | Gemeinsame Capability-/Kontextkomposition. `441b6743`→`73f652fe` entfernt tatsächlich Blindcode; Quellen waren nicht drop-in gleichwertig. |
| Free/Rollout und native Seedbreite | Policy-Rollouts gegenüber freier Interaktion, fixed0 gegenüber broad8, Reset-/Seedmapping-/Startbedingungen | Gemeinsamer Runtime plus explizite Bedingungen. Guards/Admissions haben historisch dafür zusätzliche Quellenwege erzwungen. |
| OpenCode | Python/Shell versus native typisierte Tools, Journal, full/compact-Kontext, Modelle | Backend und Informations-/Arbeitsregeln. Current OpenCodeadapter unterstützt sol/terra/luna; keine drei Laufzeitpakete nötig. |
| Externe Suche | S/B/R gegenüber S/R; C4-Bridge versus K4, 300s versus 900s Generation, F8 versus F2, Feedback-/Validierungs-/Auswahlregeln | Gemeinsamer Controller/Evaluator mit vollständig erhaltenen Schleifenregeln; heutiger S/R-K4-Pfad deckt frühere Kombinationen noch nicht ab. |
| Nachträgliche Eingriffsdiagnosen | Modifizierte Layouts/Hazards, paarweise Seeds, unveränderte eingefrorene Policies, Fehler-/Panelregeln | Eigenständiges Evaluationsprotokoll mit Interventionsadapter, kein neuer Learner und kein dauerhafter Frameworkfork erforderlich. |

Quellfixes können trotzdem wissenschaftlich relevante Aufgabenänderungen enthalten. Native Reset-/Seedmapping-Fixes, Aktionsabbildungen, Startup-NOOPs und öffentliche Objektprojektionen dürfen nicht als reine Metadaten abgetan werden. Beispielsweise haben KingKong, MsPacman, Asterix und Pong unterschiedliche action_set-/ALE-Zuordnungen im Runtime und Sensor-/HUD-Projektionen. Ein gemeinsamer Spielname beweist keine äquivalente Beobachtungs-/Aktionsschnittstelle. Diese Verträge müssen bei der Migration pro Spiel verglichen und bewusst festgelegt werden.

## Konkrete gegenwärtige main-Lücken

1. **Historische Konfigurations-/Datenmigration fehlt:** `src/jaxatari_harness/preparation.py:119` lädt ausschließlich eigene neue Reservierungen, vergleicht Paket, Commit, Registry, Recipe und Executables und verweigert impliziten Restart. Das ist keine Importfunktion für den Altbestand. Unveränderte alte Runverzeichnisse sind daher keine aktuellen Startrezepte.
2. **Evaluationsaggregation:** `src/jaxatari_harness/assessments.py:102` erzwingt bounded-complete-panel-primary, während `configs/methods/v512.json:121` natural-only deklariert. Das muss auflösbar sein, bevor entsprechende alte Bedingungen als übernommen gelten. Ein gemeinsamer Evaluator mit expliziter Aggregation genügt grundsätzlich.
3. **Suche:** `controllers/search_contracts.py:40` und `search_evaluator.py:112` akzeptieren nur S/R; die K4-Prüfung steht in search_contracts.py. Historisches B, die frühere C4-Komposition und 300s/F8-Regeln dürfen nicht stillschweigend auf heutiges S/R/K4/F2 umgedeutet werden.
4. **OpenCode-Recovery-Zustand:** `jaxatari-mspacman-ocopt-sol-{full,compact}-recovery-20260913` enthielten HANDOFF.md, PRIOR_PUBLIC_RESULTS.json, PRIOR_RESEARCH_JOURNAL.json, parent_policy.py und ältere Policies als eingebrachten Zustand. Ein frischer Capsulebau reproduziert das nicht. Technisch sauber wäre ein logischer Run mit Fortsetzungsabschnitten und Elternbezug. Resume bleibt interne Fehlerbehandlung, keine neue Forschungsmethode. Ob genau dieser Recovery-Zustand nochmals nachgestellt werden soll, ist eine Einzelentscheidung; historische Findings sind kein Default für frische unabhängige Discovery.
5. **Innere Template-/Vertragskomposition:** `configuration.py:32-39` kopiert weiter contract/game_overrides/game_removed; capsule_conditions.py:15ff bearbeitet Prompt-/Pythonliterale per Textersetzung. Das ist noch keine vollständige interne Entflechtung. Die Tatsache, dass viele Namen anwählbar sind, ist kein Beweis für einen konsolidierten semantischen Kern.
6. **Interventionsdiagnosen:** Kangaroo-Modadapter und die Frostbite/MsPacman-Diagnostik müssen als gemeinsame Evaluationsfunktion beziehungsweise Diagnosewerkzeug übernommen werden, wenn auch diese Experimente erneut aufrufbar sein sollen. Sie liegen teilweise außerhalb des generierten Index.

Diese Lücken begründen Arbeit im gemeinsamen Kern beziehungsweise in der Datenmigration. Sie begründen für sich keine dauerhaften Alternativpakete.

## Die praktische OCAtari-Ausnahme

Die zwei KingKong-Runs am `8a4f190e66804da9a5f85d49b36288140e136668` und der DonkeyKong-Run am `4180512dced48a003addb1f7a316bf0b05b7b15a` sind echte andere technische Umgebungen. Die Quellen verwenden `arcade/infrastructure/backend.py`, ALE/Gymnasium/OCAtari, RAM-/Objektverarbeitung und eigene Snapshot-/Sticky-RNG-Zustände; requirements.txt enthält ale-py, gymnasium[atari], numpy und ocatari. Der heutige JAX-Spielruntime ist dafür kein gleichwertiger Ersatz.

Man könnte einen ALE-Adapter in main integrieren. Ein ausdrücklich gepflegtes alternatives OCAtari-Paket ist angesichts des anderen nativen Stacks ebenso sinnvoll und näher am vorgeschlagenen Tagbegriff. Es wäre eine technische Alternative; die bloßen Methoden-/Modell-/Spielparameter innerhalb dieses Stacks verlangen keine weiteren Tags. Ob diese drei explorativen Altversuche noch erneut aufrufbar sein sollen, sollte separat entschieden werden. Die Matrix hält sie deshalb als begründeten Alternativkandidaten fest, nicht als Portpflicht in JAX.

## Registry-only-Diagnosen und zusätzliche neun Quellenanker

Acht Registry-only-IDs sind bereits in technischen Paketen archiviert, darunter abgeschlossene posthoc-Evaluationen und die Kangaroo-/KingKong-/Seaquest-Diagnosen. Die fünf Mod-transfer-ID-Reservierungen fehlen hingegen im Index vollständig, obwohl ausgeführt:

- `7864612c54bc45e00f28c8480cd99ac10ca22af2`: Kangaroo erstes Mod-transfer, status failed; tatsächliche Runtime-Erweiterung um sechs Mods.
- `57b56171768ce2dce9b315eb6b5a7efc23ffa801`: derselbe Evaluator mit Seatbelt-Preflight/Nullaktionsfehlerfix, successor completed.
- `a539784a1206a65223379bc2c4a2fd57cffe291d`: vierte Policy (v4.1.2) im selben Evaluationsrahmen, completed.
- `1f11535702674d066e8e78b932d3f20206afef4c`: gepaarte Frostbite-/MsPacman-Moddiagnose, gemeinsames Elternverzeichnis `.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01/`; runtime-before bestätigt Quelle, results.json weist 982 completed / 8 failed / 991 started Episoden aus. Queue-Status ist zum 28. Oktober noch running und kein Beleg für heutige aktive Prozesse.
- `ee7fe749692107f20bfc4d3956f57666a991fa70`: Kangaroo-Seeddiagnose; Resultat completed trotz älterem prepared/reserved-Status.
- `5eef3127f96284290db908b9bace1c65a1573987`: KingKong-Variation-/Loadingclosure-Diagnosen, darunter Sicherheits-/Pfadnormalisierungsfixes.
- `7252985f8f1aefed375e8a0d30fd37a66ad246f0`: Seaquest-Checkpointqualifikation, Commit ändert Evidenz/Vertragsdokumente.
- `47dfea900c668865ccde4c707f4f4a5cf0b669a6`: Seaquest-Returnskill-Collector/Fehlerqualifikation.
- `40786dfbf43ae2ceb391d3915a3658a60e769469`: Seaquest-Repair-/Mechanismusdiagnose, Beobachtungsunterschiede und Vor-Runtime-Fehler sind bewusst Teil der erhaltenen Diagnose.

Die vier fehlenden Paper-Vorbereitungskennungen haben lokal nicht mehr vorhandene Registrypfade. Ihr tatsächlicher Ausführungsumfang wird nicht aus reserved abgeleitet. Ihre Quelle cb583 ist bereits in der Hauptmatrix vertreten. Viewing/Noop- und Frostbite-Repeat-Artefakte sind lokal vorhanden und teils completed; sie verwenden bereits gezählte Quellen 397cb59f/982285a5.

## Prüfbarkeit und vollständige Zuordnung

Die folgenden Dateien gehören zusammen:

- [Konsolidierungsmaßstab](CONSOLIDATION_SCOPE.md): präzisierter Zielumfang und verbleibende innere Kopplung.
- [Quellenmatrix](MATRIX.md) und [vollständige Zuordnung](MATRIX.json): 44 Index-Quellenzeilen, neun zusätzliche Registry-Quellenzeilen, record_ids/run_ids/Pfade, Herkunftsrollen, Klassifikation, Evidenzstärke, Austauschbarkeitsbelege und unbekannte OpenCode-Fälle.
- [Inventar](INVENTORY.json): ausgewählte lokale Metadaten. source_identities hält source/base/profile/upstream-Anker getrennt. resolved_source_commit ist ein Gruppierungsschlüssel, keine universelle Ausführungsattestation.
- [Git-Fingerprints](FINGERPRINTS.json): gezielte Gitblob-/Common-Python-Fingerprints der 44 Anker; die vollständige Pfad-/Blobliste des Arbeitsinventars wurde weggelassen. Keine Behauptung vollständiger Closureidentität.
- [Registry-Abdeckung](REGISTRY_COVERAGE.json): 21 Registry-only-IDs und Zuordnung zu technischen Paketen/Statusmetadaten. Nur ausgewählte Felder, keine vollständigen Registryeinträge und keine Allokationsautorität.
- [Prüfnachweis](EVIDENCE.json): Eingabefingerprints, unabhängig überprüfte Quellvergleiche und Strukturprüfungen.

Die Zuordnung ist eine statische Migrationsbewertung. „Konfigurations-/Datenmigration“ bedeutet keinen erfolgreichen Laufzeitnachweis sämtlicher historischer Optionen auf heutigem main. Die separat benannten übergreifenden Lücken müssen vor der Abnahme geschlossen werden.

Keine Registry, Seedreservierung, Installation, Runartefakte oder Quellen wurden geändert. Es wurden keine echten Modell-/Spiel-/Evaluationsruns und keine Uploads ausgeführt.
