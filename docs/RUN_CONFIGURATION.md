# Runs, Evaluationen und Ausführungsnachweise

Stand: 26. Oktober 2026. Die vereinfachte Schnittstelle ist implementiert und
synthetisch geprüft. Sie ist noch **nicht als produktive Route installiert**.
Bestehende Routen, Reservierungen und Runverzeichnisse behalten ihre Verträge.
Die [Bestandsprüfung und Grenzen](../research/jaxatari/coordination/run-configuration-20261026/RESULT.md)
halten den überprüften Umfang fest.

Für neue Konfigurationen gibt es zwei Eingaben: eine Lernkonfiguration unter
[`configs/runs/`](../configs/runs/) und ein unabhängig verwendbares
Evaluationsprotokoll unter [`configs/evaluations/`](../configs/evaluations/).
`runtime.json` entsteht automatisch und enthält die ausgeführten Details.
Studien sind Forschungsdokumente, die Runs und Evaluationen referenzieren.
Sie sind keine Voraussetzung für Reservierung, Ablage oder Ausführung.

## Lernkonfiguration: sämtliche akzeptierten Felder

```json
{
  "task": {"game": "seaquest", "starts": [0]},
  "learner": {"model": "gpt-6.1-sol", "reasoning": "xhigh"},
  "method": {"profile": "rollout", "rollout_frames": 100000},
  "budget": {"frames": 1000000}
}
```

Die vier Abschnitte sind Pflicht. Unbekannte Felder werden abgewiesen.
Die ausführbare Definition steht in
[`configuration.py`](../src/jaxatari_harness/configuration.py), Funktionen
`validate_run`, `validate_evaluation` und `compile_run`.

| Feld | Bedeutung und zulässige Werte | Vorgabe |
|---|---|---|
| `task.game` | Spiel: `seaquest`, `frostbite`, `kingkong`, `donkeykong`, `kangaroo`, `mspacman`; verfügbare Kombinationen siehe unten | Pflicht |
| `task.starts` | Nichtleere Liste verschiedener, wiederverwendbarer Lernseeds, ganze Zahlen 0 bis 99.999.999 | Pflicht |
| `task.sticky` | Wahrscheinlichkeit für sticky actions, Zahl zwischen 0 und 1 | 0 |
| `learner.model` | Expliziter Modellname; die Laufzeit prüft die Modellzulassung | Pflicht |
| `learner.reasoning` | Expliziter Reasoning-Aufwand; Laufzeitprüfung gemeinsam mit dem Modell | Pflicht |
| `method.profile` | `interactive`, `rollout`, `sessions`, `system-identification` | Pflicht |
| `method.rollout_frames` | Fester Horizont pro Rollout, positive durch 4 teilbare native Frames; ausschließlich bei `rollout` | 100.000 |
| `method.validation` | Benannte geschützte Foldgruppen, jeweils Liste von nichtleeren Seedlisten; siehe Methoden | Keine bei `interactive`, `rollout`, `sessions`; Pflicht bei `system-identification` |
| `budget.frames` | Positives Gesamtbudget nativer Lernframes; umfasst alle Lernwerkzeuge | Pflicht |
| `budget.seconds` | Optional explizit gesetzte Lernzeitgrenze, positive ganze Sekunden | Technische Sicherheitsgrenze 7.200 s wird intern erzeugt |

Alle Lern- und Validierungsseeds müssen untereinander disjunkt sein.
Es gibt kein zusätzliches allgemeines `seed`-Feld. Modellzufall ist durch die
zugrunde liegende Backend-Schnittstelle nicht separat seedbar. Spielseeds sind
keine Garantie unterschiedlicher Anfangszustände: deterministische Bindungen
können verschiedene IDs auf denselben Spielverlauf abbilden.

### Was ein Profil hier bezeichnet

`method.profile` wählt nur das angebotene Arbeitsverfahren. Spiel, Modell und
Budgets sind getrennte Angaben. Es gibt keine neu anzulegende Profildatei je
Spiel, Studienarm oder Seedbreite.

| Profil | Arbeitsangebot | Geschützte Validierung |
|---|---|---|
| `interactive` | A2/A3-artige interaktive Experimente, Zustände/Checkpoints, History und Policy-Auswertungen über den gemeinsamen Broker | Optional beide Gruppen `validation-a` und `validation-b`; A vor B |
| `rollout` | Ausschließlich synchrone, vollständige Policy-Rollouts bis zum festgelegten Horizont oder natürlichen Spielende sowie deren eigene History | Optional dieselben beiden Gruppen |
| `sessions` | v3-Sitzungswerkzeuge, Checkpoints und lokale Arbeit mit Policy-Gedächtnis | Keine geschützten Gruppen |
| `system-identification` | Klassische v4-Werkzeuge plus `MODEL.md`, `FRONTIERS.md` und bedingtes Stopzertifikat | Beide Gruppen `model-validation` und `promotion`; Modellvalidierung vor Promotion |

Jede angegebene Gruppe muss für einen erfolgreichen Abschluss mindestens einen
Fold durchlaufen. `sessions` hat Quellen für Frostbite/Kangaroo;
`system-identification` für Frostbite/Kangaroo/Ms. Pac-Man. Die beiden ersten
Profile haben Quellen für alle sechs oben genannten Spiele. Fehlende
Methoden-/Spielkombinationen werden abgewiesen. Diese Verfügbarkeit ist kein
Nachweis einer echten Ausführungsqualifikation aller Kombinationen.

Die Namen bezeichnen Werkzeugfamilien im heutigen gemeinsamen Kern. Sie
behaupten keine identische Wiederholung eines historischen A2-, A3-, v3- oder
v4-Runs. Insbesondere haben alte v3/v4-Scaffolds teilweise andere Backends,
Policy-Verpackung, Prompts und Auswahlregeln. Deren ursprüngliche Verträge
bleiben im historischen Rezept erhalten.

## Evaluationsprotokoll: sämtliche akzeptierten Felder

```json
{"starts": {"fresh": 20}, "frames": 800000}
```

| Feld | Bedeutung |
|---|---|
| `starts.fresh` | Positive Anzahl neuer Seeds aus dem exklusiven Namespace der bestehenden Registry ab 100.000.000 |
| `starts.development` | Alternativ eine nichtleere Liste wiederverwendbarer Lernseeds der referenzierten Policy; ausdrücklich Entwicklungsdiagnostik |
| `frames` | Positiver, durch 4 teilbarer nativer Horizont **pro Episode** |

Genau eine der beiden Seedangaben ist erlaubt. Es gibt keine Liste beliebig
wiederzuverwendender Finalseeds und keinen automatischen Retry. Bereits
verbrauchte Finalpanels bleiben frühere Ergebnisse. Technische Wiederholungen
brauchen weiterhin einen eigenen ausdrücklich vereinbarten Vertrag.

Die Evaluation referenziert bei ihrer Reservierung einen vorhandenen Run mit
verifizierter eingefrorener Policy. Ein eigener Eintrag unter
`.runs/<spiel>/<evaluation-id>/` enthält Protokoll, Elternreferenz, Policyhash,
Reservierung, Evaluator-/Umgebungsidentität, Episoden und Ergebnis. Er verwendet
denselben bestehenden Registry-/Lockmechanismus. Es werden keine Dateien im
Elternrun ergänzt oder umgeschrieben. Auch ältere Runs mit passender
Freeze-Evidenz sind referenzierbar; ausgewählte Simulator-, Asset-, Interpreter-
und Paketidentitäten müssen passen. Fehlende Evidenz wird nicht erfunden.

Abweichende Evaluationshorizonte machen Lernläufe nicht zu verschiedenen
Lernbedingungen. Ergebnisvergleiche müssen weiterhin zu demselben Protokoll
passen oder durch zusätzliche Auswertungen hergestellt werden. Neue
Evaluationsseeds beseitigen mögliche Adaptivität nach bereits gesehenen
Ergebnissen nicht; dieser Zusammenhang gehört in die Studienbeschreibung.

## Was automatisch aufgezeichnet wird

`runtime.json` hält das erzeugte effektive Rezept, dessen Hash, die Reservierung,
ausgewählte Laufzeitidentität sowie Budgetverbrauch, Policyhash und Abschluss
beziehungsweise Fehler fest. Das Format ist ein Ausführungsnachweis und keine
zweite editierbare wissenschaftliche Konfiguration.

Intern festgelegt sind derzeit Codex mit dem isolierten A3.2-Kontext, native
Semantik mit Action Repeat 4, keine Startup-Noops, `v4-split-first`-Seedabbildung,
ungeclippte Rewards, eine abschließend gespeicherte `policy.py` mit Standardbibliothek
und maximal 200 KB sowie 512 MiB öffentliche History. Die letzte gültig
gespeicherte Policy wird eingefroren; keine Auswahl anhand einer Finalevaluation.
Die bestehenden Prozess-, Speicher- und Antwortgrenzen werden durch die
gepinnten Quellen identifiziert. Evaluations-Sicherheitszeit: 7.200 s je Episode.

Diese Angaben verschwinden aus dem Eingabeprofil, **nicht aus der Evidenz**.
Ein Prozessabbruch oder erschöpfter Historyspeicher kann wissenschaftlich
relevant sein und bleibt im Ausführungsnachweis sichtbar. Die gleiche kleine
Konfiguration allein beweist daher keine vollständige Vergleichbarkeit über
verschiedene Implementierungsstände hinweg.

Für den bestehenden Broker wird weiter ein `recipe.json` erzeugt. Es ist ein
internes Kompatibilitätsformat; eine zusätzliche manuelle Rezeptpflege entfällt.
Lernreservierungen enthalten keine Finalseeds. Lernen endet nach dem Freeze;
eine Evaluation muss unabhängig ausgewählt und reserviert werden.

## Bestehende Rezepte lesen und ohne Verlust aufteilen

```sh
# Prüfung und Capsule-Export: keine Reservierung, kein Learner, kein Spielstart.
python3 tools/run_scaffold.py run inspect configs/runs/seaquest-rollout.json
python3 tools/run_scaffold.py run inspect configs/runs/seaquest-rollout.json --runtime
python3 tools/run_scaffold.py run export configs/runs/seaquest-rollout.json /tmp/seaquest-capsule
python3 tools/run_scaffold.py evaluation inspect configs/evaluations/fresh20-800k.json

# Neue externe Ansicht; der ursprüngliche Run bleibt unverändert.
python3 tools/run_scaffold.py run split /pfad/zum/alten/run /tmp/run-ansicht
python3 tools/run_scaffold.py run restore /tmp/run-ansicht
```

`split` erzeugt `run.json`, `evaluation.json` und `runtime.json`. `restore`
prüft die unveränderten Ansichten und rekonstruiert das ursprüngliche Rezept
identisch auf Ebene des kanonischen JSON. Die vollständige historische Fassung
bleibt maßgeblich; eine kompakte Ansicht erklärt historische Sonderverfahren,
sie aktiviert diese nicht im neuen Compiler. Zusatzdiagnostik, alte Auswahlregeln
und technische Sonderverträge bleiben im vollständigen Nachweis erhalten.

Erst nach separater Qualifikation und Installation der Quellen sind die
mutierenden Befehle verfügbar: `run reserve|start CONFIG --run-id ID --learner
PATH --python PATH` und `evaluation reserve|start CONFIG --run RUNPATH
--evaluation-id ID --python PATH`, jeweils über `tools/run_scaffold.py`.
`execute VERZEICHNIS` führt eine unverändert gebundene Reservierung aus.
Die Quellen müssen exakt und sauber installiert sein. Ohne die neue Route wird
ein Start abgewiesen. Diese Änderung aktiviert kein Paket und startet keinen Run.

## Studien und historischer Bestand

Eine Studie kann in ihrer bestehenden Markdown-/JSON-Dokumentation Runpfade,
Run-IDs und getrennte Evaluationspfade aufführen. Derselbe Run kann in mehreren
Studien vorkommen, einschließlich älterer Runs ohne Studienmetadaten.
Ein eigener technischer Studienmanager oder ein neues Studien-ID-Schema ist
dafür nicht erforderlich. Alte Queuepläne und `study-*`-Profile bleiben datierte
Ausführungsevidenz. Neue Konfigurationen und Reservierungen brauchen sie nicht.

`configs/scaffolds/` enthält weiterhin historische Verträge und eingefrorene
Quellen-/Capabilitybeschreibungen, die der Compiler intern verwendet.
Die Paperverfahren behalten ihre eigenen historischen Schnittstellen und
Forschungsverträge. Sie sind kein allgemeiner Standard für neue Runs.
Löschung oder Archivierung einzelner Altbestände wurde nicht vorgenommen.
