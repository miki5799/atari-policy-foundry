# Forschungsmodell

```mermaid
flowchart TB
    T[Spiel und Dynamik] --> V[Experimentvertrag]
    W[Werkzeugangebot] --> V
    I[Feedback und Instruktionen] --> V
    S[Starts und Budget] --> V
    L[Learner und Backend] --> V
    Z[Lernziel und Evaluation] --> V
    V --> P[Zulässige Handlungen und dokumentierte Bedingungen]
```

## Die Begriffe

**Experiment / Run:** eine reservierte Ausführung mit festgelegter Konfiguration,
Quellpaket und Laufzeitidentität. **Learner:** der Agent, der während des
Lernbudgets Code schreibt und öffentliche Experimente durchführt. **Policy:** das
abgegebene Python-Programm, das aus Beobachtungen Spielaktionen bestimmt.
Learner und Policy haben unterschiedliche Aufgaben und Ausführungsumgebungen.

**Capsule:** das exportierte Arbeitsverzeichnis des Learners. **Broker:** die
vertrauenswürdige Instanz, die erlaubte Anfragen ausführt und Ressourcen zählt.
**Start:** ein Anfang einer Spielepisode. **Panel:** eine festgelegte Menge solcher
Starts für einen gemeinsamen Test. **Freeze:** die unveränderliche Erfassung der
gewählten Policyquelle. **Assessment:** eine eigene Bewertung nach dem Freeze.

## Werkzeugangebote

| Angebot | Tatsächlicher Zugang | Geeignete Arbeitsweise |
|---|---|---|
| `policy-tests` | Vollständige Policy einreichen und synchron testen; bei Trajectory auch öffentliche Testhistorien lesen | Lernen über Policyversuche mit kontrollierter Rückgabe |
| `free` | Policytests und interaktive Sessions mit Schritten, Rollouts und Historien | Freie Untersuchung aus öffentlichen Beobachtungen |
| `classic` | Zusätzlich Checkpoints, Restore und Vorhersagetests | Wiederholbare lokale Verzweigungen |
| `instruments` | Checkpoints, Vorhersagetests und öffentliche Instrument-/Repair-Helfer | Fehlerfälle und lokale Entscheidungsverträge untersuchen |
| `hypotheses` | Instrumente plus ausführbare Hypothesenvergleiche | Konkurrierende Vorhersagen an passenden Zuständen prüfen |
| `interactive` | Synchrone Policytests, Sessions mit Checkpoints und brokerseitigen Policy-Rollouts, ohne Vorhersage- oder Instrumenthelfer | Studienarme C und D (`apf-c-native-game`, `apf-d-shell-game`) |
| `none` | Nur die Einreichung | Studienarm L0 (`apf-l0-prior`, `feedback: blind`) |

Offers are three nested levels of rights: policy tests, sessions, and sessions
with checkpoints (`classic`, `instruments` and `hypotheses` grant the same
operations; `interactive` adds `rollout`, which runs a policy source in the
isolated policy process from a session's state). Above `classic` an offer adds files only: instrument, repair and
hypothesis helpers are ordinary Python in the capsule, not extra privileged
simulator operations. The broker operation `probe` no longer exists; a
comparison of branches is a loop of restore and actions, or `compare_actions`.
A comparison between `policy-tests` and an interactive offer sets
`tests.mode: sync` and `feedback: trajectory` on both arms, otherwise the arms
also differ in test mode.

The capsule states the conditions. Only `instructions` and `journal` ask for a
way of working. Only the contract grants rights. Instruction comparisons hold the
offer fixed.

## Werkzeuge, Information und Anleitung getrennt wählen

`feedback` bestimmt bei `policy-tests`, was aus einem Test zurückkommt:
`blind` zeigt Zulassung und Quellenidentität, `scalar` zusätzlich skalare
Episodenresultate, `trajectory` außerdem öffentliche Historien. Interaktive
Angebote benötigen `trajectory`, weil sie Beobachtungen direkt liefern.

`instructions` verändert die Aufgabe: freie Policyentwicklung, Modellbildung,
Repair oder Hypothesenarbeit. Eine Modellinstruktion verleiht keine neuen Rechte.
Repair- und Hypotheseninstruktionen benötigen die passenden Werkzeuge.

`journal` ist davon unabhängig: `off`, Hinweise zu Notizen oder strukturierte
Deklarationen mit später zugeordneten Belegen. Ein Journal ist kein Abgabegate.
Backend und Transport bestimmen, wie der Learner angesprochen wird; sie ersetzen
nicht die Prüfung der Werkzeugrechte durch den Broker.

## Drei verschiedene Horizonte

Nicht verwechseln:

- **Lernbudget:** insgesamt verfügbare native Spielframes und Wandzeit.
- **Policytest:** begrenzte Messung während des Lernens, mit eigener Länge.
- **Lernziel / unabhängige Evaluation:** Return bis zum natürlichen Ende oder
  bis zu einem ausdrücklich benannten Horizont.

Ein Learner kann auf natürlichen Episodenreturn optimieren und dennoch kurze
Tests wählen. Diese Tests sind dann begrenzte Messungen, keine abgeschlossenen
Bewertungen des vollständigen Lernziels. Standardmäßig wählt der Learner die
Länge jedes Tests selbst; wie er kurze und lange Tests verteilt, ist damit
selbst eine Beobachtung.

## Zwei Controller

Der autonome Controller lässt einen Learner innerhalb seines Budgets arbeiten.
Die externe Suche verwendet vier werkzeugfreie Generierungsgelegenheiten,
private A-/V-Panels
und externe Auswahl. `independent` erzeugt unabhängige Kandidaten; `revision`
darf eigenen vorherigen Code und dessen A-Mittelwert verwenden. Das ist keine
weitere interaktive Werkzeugstufe.

**Quellen:** [Compiler](../../src/jaxatari_harness/configuration.py),
[Operationsrechte](../../src/jaxatari_harness/tool_offers.py),
[Capsule-Inhalte](../../src/jaxatari_harness/resources.py),
[generierte Instruktionen](../../src/jaxatari_harness/capsule_conditions.py).

Weiter: [Rezepte](02-rezepte.md).
