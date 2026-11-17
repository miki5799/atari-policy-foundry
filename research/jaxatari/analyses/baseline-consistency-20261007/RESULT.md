# Konsistenzprüfung der Baseline-Scaffolds A2.x und A3.x

Stand: 7. Oktober 2026. Coordinator-Review, keine unabhängige Discovery.
Canonical Onboarding auf main gelesen; ältere Branches als Implementierungsquellen
beibehalten. Keine Policy-, Runtime-, Run- oder Ergebnisänderungen.

## Umfang und Gesamturteil

Geprüft: A2@ae47b81, A3@0984344, A3.1@45a5d44, A3.2@5bf7f66.
Zusätzlich A3s tatsächlicher A2-Elternstand donkeykong-a2-20260928@99dd673.
Ein separater kanonischer A2.1-/A2.2-Branch existiert in den lokalen Branches nicht.
Die wesentlichen Variantenunterschiede sind implementiert. Vollständige
Startfähigkeit, konsistente Ergebnisklassifikation und unabhängige Validierung
sind damit jedoch nicht durchgehend gegeben.

| Eigenschaft | A2 | A3 | A3.1 | A3.2 |
|---|---|---|---|---|
| Sticky-Wahrscheinlichkeit | 0.25 | 0 | 0 | 0 |
| Action repeat | 4 | 4 | 4 | 4 |
| Lernframes | 1M | 1M | 20M | 1M |
| Lernzeit | 7200 s | 7200 s | 7200 s | 7200 s |
| Finale Frames/Episode, maximal | 800K | 800K | 20M | 800K |
| Finale Zeit/Episode | 7200 s | 7200 s | 7200 s | 7200 s |
| History-Speicher | 512 MiB | 512 MiB | 512 MiB | 512 MiB |
| Unterstützte Export-Spiele | 5 | 6 | 6 | 6 |
| Finale Seeds | 20 | 20; Kangaroo [0] | 20; Kangaroo [0] | 20; Kangaroo [0] |
| Isolierter, versionsgebundener Codex-Startkontext | nein | nein | nein | ja |

Alle behalten sechs öffentliche Dateien, öffentliche History, Exploration 0–7,
einmalige A/B-Folds, Single-file-Policy und das Verbot von öffentlichem Restore.
A3.2 ist ein direkter A3-Abzweig; sein kleineres Budget gegenüber A3.1 ist beabsichtigt.

## Befunde

### 1. P1: A2-Standardexport ist auf dem aktuellen Host nicht startfähig

`A2:research/jaxatari/scaffolds/prepare.py:39` trägt
`/Applications/ChatGPT.app/Contents/Resources/codex` ein. Dieser Pfad fehlt.
Der vorhandene CLI-Pfad endet auf `codex-cli/bin/codex`; A3.x verwendet ihn.
A2s sechs Tests bestehen trotzdem, weil sie die CLI-Existenz nicht prüfen.
Die Reservierung erfolgt vor dem Supervisor-Preflight: Ein unveränderter Standardstart
kann damit einen nicht startfähigen Run samt reserviertem Panel hinterlassen.
Historische Starts mit separat angepasster Konfiguration sind davon nicht widerlegt.
Empfehlung: Den aktuellen Startpfad vor Reservierung prüfen und eine explizit
versionierte A2-Wartungsrevision bereitstellen; historische Konfigurationen erhalten.

### 2. P2: Horizon-Censors können als uneingeschränkt completed erscheinen

In allen vier Branches setzt `common/broker.py:final_episode` sowohl Game-over
als auch Decision-guard auf `status="completed"`. `common/supervisor.py:main`
aggregiert alle completed-Returns und setzt bei vollständiger Anzahl den gesamten
Run auf completed, auch wenn alle Episoden nur den Guard erreicht haben.
Die aus dem tatsächlichen AST ausgeführte Summary mit einem künstlichen Guard-
Ergebnis erzeugt überall completed, Mittelwert 123, null natürliche Episoden.

`guard_censored`, `outcome` und natürliche Mittelwerte erhalten die Unterscheidung;
es gehen keine Rohinformationen verloren. Die allgemeinen completed-Aggregate
passen aber ohne zusätzliche Scope-Angabe nicht zum RUN-Ziel vollständiger Episoden
und zur TOOLS-Warnung vor Gleichsetzung von partiellen und vollständigen Returns.
Empfehlung: Technischen Abschluss und Episodenende getrennt klassifizieren,
Horizon-Statistiken ausdrücklich benennen, natürliche Statistiken separat halten.
Gilt auch für die unterschiedlichen 800K-/20M-Horizonte bei Variantenvergleichen.

### 3. P2, methodisch: Kangaroo-A/B-Folds schützen keine unabhängigen Starts

A3.x behält die A/B-Folds 8–23 und verlangt mindestens einen Fold pro Stage.
Der gepinnte Upstream c805a3d ignoriert den Reset-Key bei Kangaroo; Sticky=0 und
keine Startup-Aktionen liefern bei gleicher deterministischer Policy identische
Trajektorien. Die finale Ausnahme [0] wird korrekt exportiert, reserviert und
validiert, überlappt aber absichtlich mit Exploration. Unterschiedliche Seednummern
schaffen hier weder unabhängige Validierung noch einen ungesehenen Finalstart.

Belege: `common/folds.py`, `common/supervisor.py:validate_final_seeds`,
`games/kangaroo/EXPERIMENT.json`, Upstream `jax_kangaroo.py:reset`, sowie mains
bestehender Kangaroo-Protokollbeschluss vom 5. Oktober. Kein neuer Gameplay-Test.
Die beabsichtigte Final-Ausnahme ist kein Allocatorfehler. Inkonsistent bleibt die
allgemeine Interpretation als geschützte/held-out Validierung. Zufällige Policies
können variieren; das macht die Umgebungssamen nicht zu unabhängigen Starts.
Empfehlung: Kangaroo ausdrücklich als deterministischen Reproduktionstest ausweisen;
eine Änderung der Trainings-Folds als eigene Protokollrevision behandeln.

### 4. P2, Kapazitätsrisiko: A3.1 erhöht Frames ohne History-Kapazität

`A3.1:common/experiments.py:28–33` behält 512 MiB. Der direkt daneben stehende
Kommentar begründet diese Größe anhand eines 1M-Frame-Vertrags. Jeder Übergang
wird weiter gespeichert, Schließen erstattet keinen Speicher; ab der Grenze
blockieren weitere Schritte/Resets. Für 20M Frames bzw. etwa 5M Übergänge bleiben
im Mittel nur rund 107 Byte je Übergang, noch ohne Reset-/Metadaten.

Das ist kein nachgewiesener Abbruch sämtlicher A3.1-Runs: Kompression und Spiel
bestimmen den Verbrauch, 20M ist eine Obergrenze, keine Ausführungsgarantie.
Die unveränderte Speichergrenze ist öffentlich dokumentiert, aber die behauptete
Budgeterweiterung wurde nicht auf ihre praktische Nutzbarkeit geprüft.
Empfehlung: Speicherverbrauch bestehender Runs auswerten; für neue Revisionen
Kapazität skalieren oder Speicherung verlustfrei auslagern und gezielt testen.

### 5. P3: Freeze-Metadaten unterschlagen die A2-History-Fähigkeit

Alle vier `common/supervisor.py` schreiben weiterhin
`learning reset/step/evaluate only` in `freeze.json.information_contract`.
Seit A2 erlaubt `Broker.public_dispatch` zusätzlich öffentliche History,
einschließlich geschützter Development-Trajektorien; TOOLS dokumentiert dies korrekt.
Dadurch ist aus dem Freeze-Vertrag allein die Informationsgrenze falsch beschrieben.
Empfehlung: Neue Freeze-Metadaten um History ergänzen; historische Dateien nicht
überschreiben, sondern bei Auswertung mit Source-/Scaffold-Identität interpretieren.

## Bestätigte Konsistenz und Vergleichsgrenzen

- A3-Runtime erzwingt Sticky=0/repeat4 in Lernen und Finale; Supervisor prüft
  Versions- und Aktionsparameter. Die synthetischen Aktionstests bestehen.
- A3.1-Exports, Broker-Defaults und Supervisor-Lernbudget stimmen bei 20M überein.
- A3.2 verändert gegenüber A3 weder Templates noch Broker, Folds, Evaluation,
  Runtime oder Sensoren. Kontextbereinigung ist separat umgesetzt.
- A3.2 pinnt CLI 0.160.0 und zwei Modellkatalogeinträge. Die neueste dokumentierte
  First-request-Qualifikation gilt für Sol6.1; Sol5.6 wurde bei diesem CLI-Upgrade
  nicht erneut geprüft. Das ist eine ausdrücklich dokumentierte Nachweislücke.
- A3 stammt vom Donkey-Kong-A2-Abzweig, nicht direkt vom kanonischen A2-Head.
  Ein Vergleich der Branch-Heads enthält daher zusätzlich Donkey Kong und
  geänderte Modell-/Launcher-Metadaten. Die Aussage „nur Sticky geändert“ gilt
  für den Spielmechanik-Vertrag am benannten Elternstand, nicht für jede Datei
  oder beliebige historische Run-Paarung.
- Gleiche Versionsnamen allein identifizieren keine gleichen Experimente:
  spätere Kangaroo-Paneländerung und A3.2-CLI-Upgrade erfolgten ohne neue Nummer.
  Source-Commit, Modell, CLI, Budget, Panel und Runtime-Hashes müssen mitgeführt werden.

## Verifikation und Grenzen

44 gezielte vorhandene Tests bestanden: A2 6, A3 11, A3.1 11, A3.2 16.
Module: test_baseline_a, zusätzlich bei A3.x test_final_panel, bei A3.2
auch test_learner_context. Python aus der vorhandenen gemeinsamen venv;
synthetische Umgebungen, keine Atari-Frames. Zusätzlich alle 23 unterstützten
Exporte frisch in temporäre Verzeichnisse geschrieben und Konfigurationen erfasst.
Die Summary-Reproduktion führt ausschließlich zwei AST-Assignments aus,
keinen Supervisor oder Evaluator. Vollständige SHAs und Messwerte: evidence.json.

Keine vollständige historische Run-/Score-Prüfung, keine neue produktive
Sandbox-/Authentifizierungsprüfung, kein End-to-end-Learnerstart und keine
Leistungs- oder Kausalitätsaussage. Null Modellaufrufe, null native Spielframes,
null neue Reservierungen oder Panelverbrauch. Bestehende Arbeitsänderungen auf
main und im ursprünglichen Checkout bleiben erhalten.
