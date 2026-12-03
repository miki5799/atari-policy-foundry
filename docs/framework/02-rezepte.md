# Rezepte und Konfiguration

## Ein vollständiger kleiner Einstieg

[free.json](beispiele/free.json) ist ein autonomes Lernexperiment ohne automatische
Abschlussbewertung:

```json
{
  "task": {"game": "seaquest"},
  "tools": "free",
  "objective": {"metric": "episode_return"}
}
```

Die ausgelassenen Felder erhalten die unten beschriebenen Defaults. Das Ergebnis
des Compilers ist Schema 3 mit einem `contract`; dessen kanonische Darstellung
bekommt einen SHA-256-Hash. Die gespeicherte `recipe.json` enthält diesen
aufgelösten Vertrag, nicht lediglich die kurze Benutzereingabe.
Unbekannte Felder werden abgewiesen.

## Autonome Konfiguration: vollständige Feldübersicht

| Feld | Standard | Zulässige Bedeutung |
|---|---|---|
| `task.game` | erforderlich | Spielkennung mit vorhandener Spielkonfiguration und öffentlichen Ressourcen |
| `task.sticky` | `0.0` | Wahrscheinlichkeit von 0 bis 1 |
| `task.startup` | `"noops"` | `noops` oder `none`; spielabhängige Aktivierung bleibt davon getrennt |
| `tools` | `"free"` | Die Angebote aus Kapitel 01 |
| `feedback` | `"trajectory"` | `blind`, `scalar`, `trajectory` |
| `instructions` | `"free"` | `free`, `model`, `repair`, `hypothesis` |
| `journal` | `"off"` | `off`, `notes`, `structured` |
| `starts.mode` | `"fixed"` | `fixed` oder `fresh` |
| `starts.train` | `8` | Positive Zahl wiederverwendbarer Train-Starts im festen Modus |
| `starts.validation_panels` | `4` | Nichtnegative Zahl einmaliger Validation-Panels; 0 schaltet sie ab |
| `starts.validation_size` | `4` | Positive Größe eines Validation-Panels |
| `tests.mode` | interaktiv `"async"`, sonst `"sync"` | Gemeinsame Testausführung mit sofortiger Jobantwort oder Warten |
| `tests.frames` | `"chosen"` | Learner wählt die Länge jedes Tests; alternativ eine feste native Framezahl, durch 4 teilbar |
| `objective.metric` | erforderlich | `episode_return` oder `horizon_return` |
| `objective.frames` | nur für Horizont erforderlich | Positive native Framezahl, durch 4 teilbar |
| `budget.frames` | `1000000` | Positives gemeinsames Lern-Framebudget, einschließlich Startarbeit |
| `budget.seconds` | `7200` | Positives Lernzeitbudget in Sekunden |
| `learner.backend` | `"codex"` | `codex`, `opencode` oder `radix` |
| `learner.model` | Codex: `gpt-6.1-sol`; OpenCode: `openai/gpt-5.6-sol` | Nichtleere Modellkennung; Verfügbarkeit prüft der Betriebsweg |
| `learner.reasoning` | `"xhigh"` | Nichtleere Reasoning-Einstellung; kein Wirksamkeitsnachweis durch den Compiler |
| `learner.context` | Codex: `"foundation"` | Bei Codex ausschließlich `foundation` |
| `learner.transport` | OpenCode und Radix: `"shell"` | OpenCode: `shell` oder `native`; Radix: `shell`, bei den Studienprofilen durch das Profil festgelegt |
| `learner.context_view` | OpenCode: `"off"` | `off` oder `snapshot` |
| `learner.profile` | Radix: `"codex-0.160"` | Nur Radix: `codex-0.160` (Codex-0.160-Code-Mode) oder `codex-0.160-direct` (direkte Unified-Exec-Werkzeuge und `apply_patch`), oder ein Studienprofil `apf-l0-prior`, `apf-l1-iterative`, `apf-a-native`, `apf-b-shell`, `apf-c-native-game`, `apf-d-shell-game` (verlangen `sync` und je `tools`/`feedback`: L0 `none`/`blind`, L1 bis B `policy-tests`/`trajectory`, C und D `interactive`/`trajectory`); eine Informationszugangsbedingung, siehe [Radix](07-radix-learner.md#learner-profiles-and-tools) |
| `learner.provider` | – | Nur Radix `codex-0.160-direct` und Studienprofile: `base_url` und `env_key` eines OpenAI-kompatiblen HTTPS-Responses-Anbieters, siehe [Radix](07-radix-learner.md) |
| `learner.compaction` | Radix: `"server"`, mit `learner.provider` `"opencode"` | Nur Radix: `server` (nur ohne `learner.provider`), `opencode` oder `codex-summary`, siehe [Radix](07-radix-learner.md#compaction) |

Action Repeat ist fest **4**, keine frei konfigurierbare Rezeptachse.
`task.simulator` wählt `jaxtari-v1` (Default) oder `jaxatari`, siehe
[SETUP.md](../SETUP.md#evaluation-environment). Die Modellnamen sind Code-Defaults dieses Stands,
keine Empfehlung oder Aussage über aktuelle Anbieter-Verfügbarkeit.

Die vorhandenen Spielkennungen sind `asterix`, `asteroids`, `bankheist`,
`breakout`, `donkeykong`, `enduro`, `frostbite`, `gravitar`, `kangaroo`,
`kingkong`, `montezumarevenge`, `mspacman`, `phoenix`, `pong`, `seaquest`,
`skiing` und `venture`.
Vorhandene Konfigurationen bedeuten nicht, dass jedes Spiel mit jedem Angebot
bereits praktisch qualifiziert wurde.

## Verbindliche Kombinationen

- Nur `policy-tests` erlaubt `blind` und `scalar`; es verlangt `sync` und
  erlaubt kein strukturiertes Journal.
- `instructions: repair` verlangt `instruments` oder `hypotheses`;
  `instructions: hypothesis` verlangt `hypotheses`.
- `starts: {"mode": "fresh"}` darf keine festen Panelgrößen enthalten.
  Es gibt dann keine separate Validation. Feste Startzahlen zusammen dürfen
  höchstens 100.000 ergeben; ihre IDs werden fortlaufend ab 0 aufgebaut.
- `tests.frames: chosen` verlangt beim einzelnen Test `decisions=N`.
- Standardmäßig legt der Learner die Länge jedes Tests selbst fest. So lässt sich
  beobachten, ob er kurze Tests für viele und vielfältige Erfahrungen und lange Tests
  für ganze Episoden gezielt einsetzt. Ganze Episoden verbrauchen
  schnell das Lernbudget. Misst ein Test weniger als das Lernziel zählt, nennt die
  Capsule das ausdrücklich, ebenso eine Abweichung der finalen Bewertung.
  Entscheidungen und native Frames sind unterschiedliche Einheiten: regulär
  entsprechen N Entscheidungen höchstens 4N Policyframes.
- `episode_return` enthält kein `frames`; `horizon_return` verlangt es.
- OpenCode unterstützt `context_view`, Codex unterstützt `context`. Für
  [Radix](07-radix-learner.md) sind Modell und Reasoning explizit erforderlich.
  `learner.profile`, `learner.provider` und `learner.compaction` gibt es nur für Radix.
  Der Snapshot benötigt `transport: native`.

## Beispiele und die jeweilige Fragestellung

| Datei | Inhalt |
|---|---|
| [free.json](beispiele/free.json) | Freies interaktives Lernen, feste Starts, kein automatisches Assessment |
| [scalar.json](beispiele/scalar.json) | Nur Policytests mit skalaren Rückgaben |
| [fresh-classic.json](beispiele/fresh-classic.json) | Neue Train-Episoden, Checkpoints und explizites Repeat |
| [hypotheses.json](beispiele/hypotheses.json) | Hypotheseninstruktion, strukturierte Belege, selbst gewählte Testlänge |
| [opencode-native.json](beispiele/opencode-native.json) | Native OpenCode-Werkzeuge mit öffentlichem Kontext-Snapshot |
| [search.json](beispiele/search.json) | Externe unabhängige King-Kong-Suche |
| [evaluation.json](beispiele/evaluation.json) | Separate 800.000-Frame-Bewertung auf 20 frischen Starts |

Die Beispiele demonstrieren unterschiedliche Bedingungen; sie sind kein bereits
kontrolliertes Studiendesign. Für einen Vergleich müssen nicht untersuchte
Faktoren angeglichen werden. Modellaufrufe oder Reservierungen führt das Lesen
oder direkte Kompilieren dieser Dateien nicht aus.

## Unabhängige Evaluation

```json
{
  "metric": "episode_return",
  "cap_frames": 800000,
  "starts": {"fresh": 20}
}
```

Dieses Objekt gehört nicht zum Lernrezept. Ein Lernlauf endet mit dem Freeze;
die Evaluation wird danach ausdrücklich mit `tools/evaluate.py` und einer eigenen
Konfiguration reserviert und ausgeführt. So beschreibt das Lernrezept nur, was
der Learner erlebt, und eine Policy kann mehrfach und unterschiedlich bewertet
werden, etwa auf einer Spielvariante.

| Feld | Regel |
|---|---|
| `metric` | Erforderlich: `episode_return` oder `horizon_return` |
| `frames` | Nur bei Horizontreturn, positiv und durch 4 teilbar |
| `cap_frames` | Nur bei Episodenreturn, positiv und durch 4 teilbar. Standard 800.000 Policyframes. |
| `starts` | Genau eine positive Anzahl unter `fresh` oder `development`. Standard `fresh: 20`. |
| `sticky` | Optionaler expliziter Override von 0 bis 1 |
| `startup` | Optional `none` oder `noops`; sonst vom Lernlauf geerbt |

`fresh` reserviert einen eigenen Seed je Episode. `development` nutzt die
ersten N wiederverwendbaren Train-Starts des Elternlaufs. Das Ergebnis trägt
`held_out: false` und enthält nur deskriptive Werte. Diese Diagnose setzt
einen festen Train-Pool voraus.

The evaluation uses the simulator the policy learned with; `simulator` selects
the other one, see [chapter 04](04-ausfuehrung-und-evidenz.md#evaluation-environment).

## Sonderfall externe Suche

Bei `search: independent` oder `search: revision` sind ausschließlich `task`,
`search`, `learner` und `budget` erlaubt. Die Generierung
erhält die öffentlichen Spiel- und Beobachtungsdokumente des gewählten Spiels
sowie die aufgelösten Run-Bedingungen. `learner` enthält nur `model` und
`reasoning`. Der aufgelöste Suchvertrag enthält keine Felder für
Learnerwerkzeuge, Rückmeldung, Testmodus oder Journal (`tools`, `feedback`,
`test_mode`, `journal`). `test_frames` legt den Horizont jeder Panelepisode fest;
`objective` ist das Ziel, das CONDITIONS.md der Generierung nennt. Frühere
King-Kong-Ergebnisse behalten ihr eigenes, im
damaligen Quellstand eingefrorenes Briefing.
Vier Gelegenheiten, zwei A-Starts und drei V-Starts, 900 Sekunden Generierungsgrenze und 100.000 Policyframes
pro Testepisode sind fest im Controllervertrag. Der Controller wählt den besten
vollständig bewerteten V-Mittelwert; bei Gleichstand die niedrigere Slotnummer.

Bei `revision` erfolgen A-Tests zwischen den Generierungen; Folgegelegenheiten
erhalten eigenen früheren Code sowie dessen A-Zusammenfassung einschließlich
Fehlerstatus. Bei `independent` gibt es keine solche Rückmeldung; A wird erst
nach Ende der Generierung gemessen. V wird in beiden Armen erst nach dem
Einfrieren der Kandidatenbank gemessen und nicht an die Generatoren gegeben.
Eine Gelegenheit wird vor der Generierung verbucht; Fehlschläge werden nicht
ersetzt. Gemeinsame Panels werden innerhalb der Suche über Kandidaten hinweg
wiederverwendet. Die spätere unabhängige Evaluation ist davon getrennt.

Vier Kandidaten auf je fünf Episoden benötigen im maximalen Fall 2.000.000
Policyframes plus Startarbeit. Das Beispiel setzt deshalb explizit 2.001.000
Lernframes. Der allgemeine 1.000.000-Default wäre keine Zusage, alle Kandidaten
über den vollständigen Horizont zu messen.

**Quelle:** [configuration.py](../../src/jaxatari_harness/configuration.py),
[recipes.py](../../src/jaxatari_harness/recipes.py),
[Suchvertrag](../../src/jaxatari_harness/controllers/search_contracts.py).

Weiter: [Werkzeuge](03-learner-werkzeuge.md).
