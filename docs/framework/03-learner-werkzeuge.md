# Die Arbeitsumgebung des Learners

```mermaid
sequenceDiagram
    participant L as Learner
    participant C as lab.py
    participant B as Broker
    participant J as Testjob
    L->>C: test(policy, train="all")
    C->>C: Policyquellen erfassen
    C->>B: submit über Mailbox
    B->>J: Test mit Startauswahl und Budget
    B-->>C: Jobkennung
    C-->>L: Jobkennung
    L->>C: job_result(job)
    C->>B: result
    B-->>L: Zustand und verfügbares Ergebnis
```

Das Diagramm zeigt den asynchronen Weg. Synchrones Testen wartet auf den
Abschluss desselben Ausführungsmechanismus. Ein Export allein enthält noch
keinen laufenden Broker; die folgenden Beispiele gehören in eine gestartete
Learner-Capsule, nicht in ein beliebiges Repository-Terminal.

## Was in der Capsule liegt

Der Export erzeugt `AGENTS.md`, `RUN.md`, `CONDITIONS.md`, `TOOLS.md` und
`run_conditions.py` aus dem Vertrag. Dazu kommen spielabhängige `GAME.md` und
`SCHEMA.md`, der gemeinsame `lab.py`-Client, `finish.py`, `reports.py` und
`policy_bundle.py`. Je nach Angebot werden `environment.py`, `predictions.py`,
Instrument-, Repair- und Hypothesen-Helfer ergänzt.

Die generierte Operationstabelle steuert den Client; der Broker prüft dieselben
Rechte selbst. Das Vorhandensein einer Python-Methode allein gewährt keinen
Zugang. Beispielsweise existiert `Environment.clone` im gemeinsamen Client,
wird im Angebot `free` aber nicht zugelassen.

## Eine Policy schreiben und abgeben

Minimaler Schnittstellen-Code, keine gute Spielstrategie:

```python
class Policy:
    def reset(self):
        self.steps = 0

    def act(self, observation):
        self.steps += 1
        return "NOOP"
```

Der Einstieg ist `make_policy()` oder `Policy()`. Das Objekt hat `act(observation)`
und optional `reset()`. Aktionen sind IDs 0–17 oder ALE-Aktionsnamen. Die genaue
Beobachtungsstruktur liefert die jeweilige `SCHEMA.md`; die Policy arbeitet mit
dem öffentlichen Sensor, nicht dem internen Simulatorzustand.

Zur Abgabe muss **genau eines** existieren: `policy.py` oder ein Verzeichnis
`policy/` mit eigener `policy.py` und lokalen Python-Modulen. Dann:

```sh
python finish.py
```

Ein Bundle nimmt alle `.py`-Dateien auf, auch Paketinitialisierer. Verschachtelte
Module benötigen `__init__.py`. Symlinks und Überschreiben von Standardbibliotheks-
Modulnamen sind ausgeschlossen. Maximal 128 Dateien und 200.000 Bytes gepackter
Quelle; nicht-Python-Datendateien werden nicht als Bundle-Abhängigkeiten erfasst.
Das Manifest hält Datei-Hashes und den Hash der ausführbaren Gesamtquelle fest.

Ein Test erfasst die Quelle zum Testzeitpunkt. Eine spätere Änderung wird dadurch
nicht automatisch Teil dieses Tests. Die Abgabe erfasst den dann gewählten Stand;
sie wählt nicht stillschweigend die beste früher getestete Policy.

## Policytests

```python
import lab

reply = lab.test(train="all")          # fester Train-Pool
# Alternativen, abhängig vom Rezept:
# reply = lab.test(train=[0, 1])
# reply = lab.test(validation=True)
# reply = lab.test(fresh=2)
# reply = lab.test(train=[0], decisions=3000)  # bei tests.frames="chosen"
```

Immer genau eine Startauswahl angeben. Optional wählt `policy=` eine konkrete
Quelle und `workers=` die angefragte Workerzahl innerhalb der zugelassenen
Ressourcen. Asynchron liefert die Antwort eine Jobkennung; über
`lab.job_result(job)` wird der Zustand abgefragt, über `lab.cancel(job)` wird
Abbruch angefordert. Ein Abbruch macht bereits gemessene Arbeit nicht ungeschehen.
Abgeschlossene Ergebnisse bleiben abrufbar. Aktuell laufen höchstens zwei
Testworker gleichzeitig; bis zu vier aktive Jobs sind zugelassen. `workers`
kann 1 oder 2 sein. Synchron wird standardmäßig ein Worker angefragt,
asynchron zwei. Diese Zahlen sind Implementierungsgrenzen, keine Rezeptachsen.

Die entsprechenden CLI-Einstiege heißen `lab.py test`, `result`, `cancel`,
`status`, `finish` und `rpc`. `--train all`, `--validation` und `--fresh N`
sind gegenseitig ausschließende Testoptionen. Bei einem Client-Timeout kann die
Anfrage weiterlaufen; die Antwortdatei muss vor einem erneuten Versuch geprüft
werden. Erneutes Einreichen ist kein kostenloser Retry.

## Interaktiv spielen und untersuchen

```python
from environment import Environment

with Environment() as env:
    observation = env.reset()  # erster fester Train-Start oder neuer Fresh-Start
    if not env.done:
        transition = env.step("RIGHT")
    rows = list(env.history())
```

`observe()` liest den aktuellen öffentlichen Zustand. `actions(sequence)` führt
vorgegebene Aktionen in Blöcken bis 256 aus. Beim Abbrechen der Iteration können
die übrigen Aktionen des bereits ausgeführten Blocks schon verbraucht sein.
`rollout(policy, max_steps=N, until=callback)` entscheidet dagegen Schritt für
Schritt und prüft die Stopbedingung nach jeder Transition. Es setzt den
Policyzustand nicht automatisch zurück. `history()` liest persistierte öffentliche
Datensätze einschließlich Reset; `reports.page` und `history_page` begrenzen nur
die Darstellung, nicht die zugrunde liegende Messung.

`environment.limits()` zeigt den aktuellen Session-, Checkpoint- und
Historienverbrauch. Die Sessionimplementierung begrenzt auf 16 offene Sessions
und 256 Checkpoints. Historienlimits hängen vom ausgewählten Laufzeitpfad ab;
ein Framebudget garantiert nicht, dass beliebig große Zusatzdaten hineinpassen.

## Checkpoints, Repeat und Policygedächtnis

`classic`, `instruments` und `hypotheses` können Checkpoints anlegen:

```python
checkpoint = env.clone(policy=policy, label="vor-entscheidung")
env.restore(checkpoint)
branch_policy = checkpoint.policy_copy()
# ... branch_policy ausführen ...
checkpoint.release()
```

Restore stellt Simulator und gespeicherten RNG-Zustand wieder her. Die
Policyinstanz muss separat kopiert werden. Modulglobale Variablen und globale
Zufallszahlengeneratoren sind keine automatisch wiederhergestellten Policyzustände.
`replay_memory(policy)` verarbeitet die öffentliche Beobachtungsfolge erneut,
ohne Frames auszuführen. Das rekonstruiert Gedächtnis, beweist aber nicht, dass
diese Policy den Checkpoint selbst erreicht hätte.

Im Fresh-Modus wiederholt `env.repeat(start_id)` einen bereits beobachteten
Train-Start desselben Laufs. Es beginnt die Episode erneut, verbraucht reguläres
Budget und erzeugt keinen neuen Seedclaim. Das ist etwas anderes als Restore
mitten in einer Episode. `free` und `policy-tests` erhalten keinen solchen
Repeat-Zugang; Fresh-Policytests ziehen jeweils neue Starts.

## Spezialisierte Helfer

| Modul / Funktion | Zweck und wichtige Grenze |
|---|---|
| `predictions.test_predictions` | Vorab deklarierte Vorhersagen aus einem Checkpoint testen; nicht gemessene Ziele bleiben unbekannt |
| `instruments.find_state` | Einen Zustand anhand öffentlicher Prädikate suchen; begrenzte erfolglose Suche ist kein Nichtexistenzbeweis |
| `instruments.run_contract` | Erfolg und Verletzung lokal prüfen; beobachtete Verletzung hat Vorrang vor gleichzeitigem Erfolg |
| `compare_policies` | Policyzweige mit expliziter Gedächtnisherkunft vergleichen |
| `compare_actions` | Gleich lange Aktionslisten und optionale Messgrößen vergleichen |
| `index_events` | Begrenzte Historienfenster finden; Scangrenzen und unvollständige Fenster bleiben sichtbar |
| `repair.record_case`, `replay_case`, `run_cases` | Öffentliche Fehlerfälle mit Versionen und Wiederholungsrezept erfassen und erneut untersuchen |
| `repair.test_decisions` | Lokale Entscheidungsvorhersagen gegen gemessene Alternativen prüfen |
| `hypotheses.find_disagreement` | Zustand mit widersprechenden Modellvorhersagen suchen |
| `hypotheses.test_hypotheses` | Vorhersagen vor den Messungen berechnen, Alternativen aus gleichem Checkpoint ausführen, Werte/Rangfolgen/Entscheidungen vergleichen |
| `run_hypothesis_cases` | Fälle erneut prüfen, wobei Metrik, Horizont, Toleranz und Alternativen erhalten bleiben müssen |
| `reports.compare_evaluations` | Fertige Tests mit passenden Starts, Bedingungen, Metrik und Horizont paaren |

Hypothesenmodelle sind Callbacks über öffentlichen Kontext und Alternativen.
Messcallbacks erhalten die tatsächlich beobachteten Daten einschließlich
Teilfolgen und Ausführungsstatus. Ein numerischer Nutzen muss wirklich gemessen
sein; fehlende Werte werden nicht zu einem erfundenen Nullwert. Erfasste
Quellmanifeste dokumentieren die deklarierte Herkunft, beweisen aber nicht
automatisch die vollständige Abhängigkeit aller Python-Callbacks.

## Journal und OpenCode-Snapshot

The instruction asks for a question and prediction before a measurement and the
observation and consequence afterwards, for `notes` and for `structured` alike
(`structured` words it for the journal tool). Only `structured` adds a tool: the RPCs
`research/declare`, `research/result` und `research/context` zur Verfügung.
Resultate verweisen auf gemessene Belege nach der Deklaration. Das strukturiert
Herkunft, bestätigt aber nicht die Wahrheit einer Hypothese und blockiert die
Policyabgabe nicht.

Der native OpenCode-Snapshot ergänzt Werkzeugausgaben um einen kurzen Stand aus
bereits erfolgreich empfangenen öffentlichen Antworten: Budget sowie Verweise
auf Job, History und Journal. Er führt keine neuen Brokerabfragen aus, ist
prozesslokal und kann veraltet sein. Er ist keine vollständige Forschungsakte.

**Quellen:** [lab.py](../../configs/scaffolds/templates/lab.py),
[environment.py](../../configs/scaffolds/templates/environment.py),
[Policybundle](../../src/jaxatari_harness/policies/policy_bundle.py),
[Instrumente](../../configs/scaffolds/templates/instruments.py),
[Repair](../../configs/scaffolds/templates/repair.py),
[Hypothesen](../../configs/scaffolds/templates/hypotheses.py),
[Vorhersagen](../../configs/scaffolds/templates/predictions.py),
[Reports](../../configs/scaffolds/templates/reports.py),
[Journal](../../src/jaxatari_harness/capabilities/journal.py),
[Snapshot](../../src/jaxatari_harness/backends/opencode/native_plugin.mjs).

Weiter: [Ausführung und Evidenz](04-ausfuehrung-und-evidenz.md).
