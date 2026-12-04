# Ausführung und wissenschaftliche Evidenz

```mermaid
flowchart LR
    R[Reset] --> A[Optionale Aktivierung]
    A --> N[Optionale 0 bis 30 native NOOPs]
    N --> H[Übergabe an Policy]
    H --> P[Policyphase]
    A -.-> B[Lernbudget]
    N -.-> B
    P -.-> B
    P --> S[Policyreturn und Policyhorizont]
```

## Eine Episode beginnt vor der ersten Policyentscheidung

Der Start ist JAXtaris `AtariWrapper` mit `noop_max=30`, `first_fire=False`
und `episodic_life=False`; die Sticky-Wahrscheinlichkeit kommt aus `task.sticky`.
Darunter liegt `StartPress` (`environments/runtime.py`): Es bildet die
gemeinsamen 18 Aktionen auf die nativen ab und führt für Spiele, die erst nach
einem Druck beginnen, im Reset einen nativen Startframe aus. Der Wrapper zieht
seine 0–30 NOOP-Frames auf dem Zustand nach diesem Reset, also nach dem Druck.
`startup: none` schaltet die NOOP-Auslosung ab, nicht den Startdruck.

Die Reihenfolge ist Absicht: In einem Spiel, das auf FIRE wartet, fallen NOOPs
vor dem Druck auf einen stehenden Startbildschirm. Von unseren Spielen betrifft
das nur Donkey Kong; dort ergeben NOOPs vor FIRE auf beiden Simulatoren für jede
NOOP-Anzahl dieselbe Episode, NOOPs nach FIRE 16 verschiedene
([Analyse](../../research/jaxatari/analyses/start-order-20261126/README.md)).
Nur Donkey Kong hat daher einen Startdruck (`activation` in `game.json`).

Startaktionen sind nicht sticky. Der Wrapper teilt den Seed in getrennte
Schlüssel für das Spiel, die Sticky Actions und die NOOP-Anzahl; ein Seed ergibt
daher auf beiden Simulatoren dieselbe NOOP-Anzahl. Bei der Übergabe beginnt das
Sticky-Gedächtnis mit NOOP. Eine Policyentscheidung wirkt regulär für vier native
Frames; ein natürliches Ende kann diese Folge verkürzen.

**Gezählt wird die gesamte ausgeführte Lernarbeit. Bewertet wird der Return der
Policyphase.** Startdruck- und NOOP-Frames werden separat festgehalten. Reward
während des Starts meldet der Wrapper nicht; er gehört nicht zum Policyreturn
(auf dem alten Simulator punktet Ms. Pac-Man während der NOOPs). Endet das Spiel
während der NOOPs, setzt der Wrapper auf den Zustand nach dem Reset zurück. Restore führt das Startprotokoll nicht nochmals aus.

### Abweichungen vom `AtariWrapper`-Standard

| Punkt | `AtariWrapper` (Standard) | Hier |
|---|---|---|
| FIRE beim Start | in jedem Spiel mit FIRE, nach den NOOPs | nur wo das Spiel ohne Druck nicht beginnt, vor den NOOPs |
| Sticky Actions | 0,25 | `task.sticky`, Standard 0 |
| Lebensverlust | beendet die Episode | beendet die Episode nicht |
| Episodenlänge | 108.000 Frames ab Reset | Entscheidungslimit ab Übergabe, Bewertung bis `cap_frames` |
| Frameskip und Reward | in `ObjectCentricWrapper`, mit Frame-Stacking, Reward-Clipping und Autoreset | vier Wrapperschritte je Entscheidung, Reward summiert, ungeclippt, Stopp am Spielende |
| Aktionen | Aktionssatz des Spiels | gemeinsame 18 Aktionen über `StartPress` |

## Starts und Reservierungen

Feste Train-IDs sind wiederverwendbar. Validation verwendet jeweils das nächste
noch nicht beanspruchte Panel; der Learner kann nicht beliebige Validation-Seeds
angeben. Die Anzahl der Panels begrenzt diesen Zugang. Diese festen
Entwicklungsstarts sind nicht mit den exklusiv frisch reservierten Starts zu
verwechseln.

Neue Fresh-Train-Episoden, externe Suchpanels und frische Evaluationsstarts werden
über die vorhandene gemeinsame Registry unter einem `flock` vergeben. Der
exklusive Namensraum beginnt bei 100.000.000. Der Broker reserviert frische
Lernstarts bei Bedarf in Blöcken von 4.096 und gibt sie lokal aus.
`private/learning-starts.json` hält beim Schließen fest, wie viele Starts er
ausgegeben hat. Das Register behält alle reservierten Seeds einschließlich
ungenutzter Blockreste und fehlgeschlagener Reservierungen. Eine fehlende Registry
wird nicht als leere Registry ersetzt.
Fresh-Repeat verweist auf die ursprüngliche Train-History; freie fremde Seeds
sind kein zulässiger Wiederholungszugang.

## Jobs und Budgets

Der Broker vermittelt Tests und interaktive Sessions. Synchroner und asynchroner
Testzugang verwenden dieselbe Jobausführung. Policyquelle und Startauswahl werden
für den Test gebunden; Ergebnisse und gemessene Präfixe bleiben dokumentiert.
Tatsächlich ausgeführte Schritte, einschließlich Startarbeit, belasten das
Lernbudget. Abbruch oder Workerfehler erstatten diese Erfahrung nicht.

Die Lernwandzeit beginnt im autonomen Ablauf beim Aufbau des Brokers nach der
Backendvorbereitung. Sie ist nicht gleich der gesamten Zeit vom Aufruf des
Startbefehls bis zum Ende einer späteren Evaluation. Speicher, Telemetrie und
Parallelität haben zusätzliche betriebliche Grenzen; sie sind keine frei
konfigurierbaren wissenschaftlichen Rezeptachsen.

Jeder Lauf verwendet unabhängig vom Backend dieselbe dauerhafte Abrechnung und
Telemetrie. Ein Frame gilt als abgeschlossen, sobald seine Anfrage abgerechnet
ist. Eine fehlgeschlagene Anfrage behält ihre volle Reservierung als Belastung.
Ein abgebrochener Lauf wird nicht fortgesetzt; nur ein unterbrochener Radix-Lauf
kann mit `tools/run.py resume` weiterlaufen
([Radix](07-radix-learner.md#resuming-an-interrupted-run)). Alle Learner erhalten denselben öffentlichen Status:
verbleibende Sekunden, verrechnete und abgeschlossene Frames, Framebudget,
Entwicklungsfolds sowie belegte und erlaubte History-Bytes. Interne
Betriebsfelder bleiben privat. Ein Standardlauf mit einer Million Frames
verlangt vorab rund 3,8 GiB freien Speicher: 1,5 GiB Datenbank und 2 GiB
Telemetrie. Komprimierung und Upload laufen nach dem Lauf im Hintergrund
und brauchen keine Reserve beim Start. Die Größen stammen aus echten
Läufen: höchstens 0,55 GiB History je Million Frames und bis zu 54.601
Telemetrieereignisse in zwei Stunden, jedes mit 16 KiB vorab zugelassen.

## Informationsgrenzen

| Rückgabe | Sichtbarer Inhalt bei Policytests |
|---|---|
| Blind | Zulassung, Fold und Policyhash; keine Returnwerte |
| Scalar | Episodenstatus, beobachteter Return, Gültigkeit, Zählwerte und eingeschränkte Panelstatistik |
| Trajectory | Zusätzlich freigegebene Historyhandles und öffentliche Startmetadaten |

Status bei `policy-tests` zeigt verbleibende Wandzeit. Fehler werden über eine
vereinheitlichte öffentliche Fehlermeldung projiziert. Historienzugriff verlangt
zuvor freigegebene Handles. Die Trajectory-Projektion enthält öffentliche
Objektfelder, keine freie Weitergabe privater Simulatorfelder. Das beschreibt
den implementierten Projektionspfad, keinen Beweis der Abwesenheit sämtlicher
möglicher zeitlicher oder betriebssystemseitiger Nebenkanäle.

## Abgabe und unabhängige Bewertung

```mermaid
flowchart LR
    W[Veränderliche Learnerquelle] --> T[Quellerfassung für Test]
    W --> F[Quellerfassung bei Abgabe]
    F --> V[Manifest und Freeze]
    V --> E[Eigene Evaluationsreservierung]
    R[Explizite Bewertungsbedingungen] --> E
    S[Eigene Startauswahl] --> E
    E --> Q[Episode für Episode und Panelstatistik]
```

Bei expliziter Abgabe wird die Quelle privat erfasst. Ohne Abgabe wird beim
regulären Ende beziehungsweise Deadline-Stopp die zuletzt gespeicherte Auswahl
geprüft. Es gibt keinen Rückgriff auf eine frühere erfolgreiche Policy, außer unter
den Radix-Studienprofilen: Endet dort das Lernen ohne Abgabe, wird die zuletzt
getestete Policy eingefroren ([Radix](07-radix-learner.md#learner-profiles-and-tools)). Ein
unerwartet fehlgeschlagener Learner vor Abgabe ist nicht einfach ein normaler
Abschluss. Fehlende, mehrdeutige oder strukturell ungültige Quellen ergeben
keine auswertbare Policy. Journal und benutzte Validation sind keine Pflicht.

Der Freeze speichert Rezept- und Policyhash, Quellenmanifest, Abschlussgrund und
Budgetstand. Eine unabhängige Evaluation verifiziert diese Quelle und hat eine
eigene Reservierung, Konfiguration und Ergebnisablage. Sie wird nach dem
Lernlauf ausdrücklich mit `tools/evaluate.py` gestartet und verweist über ihre
Reservierung auf den Elternlauf. Ihre Episoden können auf einem GitHub-Runner
laufen (`--remote`); der Host steht dann in `result['host']`.

## Resultate lesen

Die private Brokertelemetrie hält bei `effect_started` die begrenzten Felder
`operation` und `method` fest. Über `request_id` verbindet man sie mit dem
Erfolg oder Fehler in `effect_committed` und der veröffentlichten Antwort in
`response_published`. Die Labels enthalten nur kurze Operationsnamen, keine
Requestinhalte oder Policyquellen; ungültige Labels sind `null`. Frühere
Quellpakete ohne diese Felder erlauben diesen direkten Berechtigungsaudit nicht.

`episode_return` endet mit dem natürlichen Spielende oder an der Episodenkappe,
standardmäßig nach 800.000 Policyframes. Wie im üblichen Atari-Protokoll zählt
der Return bis zur Kappe als vollständiger Episodenwert; die Episode wird als
`cap` ausgewiesen, damit gekappte Episoden sichtbar bleiben. Liegt die Kappe über
108.000 Policyframes, enthält `scoring.checkpoint_means` zusätzlich den
Mittelwert, den dieselben Episoden mit einer Kappe bei 108.000 erreicht hätten. `horizon_return`
akzeptiert das natürliche Ende oder den deklarierten Policyhorizont.
Die technische Zeitgrenze von 7.200 Sekunden pro Episode wird separat als
`operational_timeout` ausgewiesen.

| Feld / Begriff | Bedeutung |
|---|---|
| `observed_prefix_return` | Beobachteter Return der verfügbaren Folge, gegebenenfalls unvollständig |
| `scoring_eligible` | Episode erfüllt die deklarierte Bewertungsregel und Abrechnungsbedingungen |
| `bounded_return` | Gültiger Bewertungswert, sonst kein Wert |
| `planned_denominator` | Vorgesehene Episodenzahl, nicht nachträglich auf erfolgreiche Fälle verkleinert |
| `valid_n` | Anzahl gültiger, passend zugeordneter Episoden |
| `primary_mean` | Nur bei einem vollständigen und eindeutigen Fresh-Panel |
| `available_case_mean` | Deskriptiver Mittelwert gültiger Teilfälle; kein Ersatz für den Hauptwert |

Ein lokaler Instrumententest trennt außerdem **Ausführungsstatus**, **Beobachtung**
und **Urteil** (`pass`, `fail`, `unknown`). Ein ausbleibender Erfolg innerhalb
eines kurzen Tests bedeutet nicht automatisch eine beobachtete Verletzung.
Gepaarte Vergleiche verlangen passende Startbedingungen, Metrik und Horizont.

## Frühere Ergebnisse mit dem neuen Vertrag vergleichen

| Vertragsstelle | Änderung, die einen Vergleich beeinflusst |
|---|---|
| Journal und Kontext | Journal und Validation sind freiwillig für die Abgabe. Der optionale native OpenCode-Snapshot enthält bereits öffentlich beobachtete Ergebnisse. Ältere Kontextvarianten behalten ihre eigene Informationsgrenze. |
| Spielstart | Zufällige 0–30 NOOPs nach einem eventuellen Startdruck über JAXtaris `AtariWrapper` (`seed_protocol: atari-wrapper-v1`) sind Standard. Läufe davor (`split-native-sticky-separate-noops-v1`) zogen 1–30 NOOPs aus einem eigenen Zufallsstrom; Bewertungen verwenden stets das aktuelle Startprotokoll und übernehmen nur die NOOP-Wahl des Lernlaufs. Während des Vorlaufs sind Sticky Actions aus, und die Vorlaufarbeit wird getrennt vom Policyreturn ausgewiesen. |
| Testhorizont | Frühere Läufe verwendeten je nach Vertrag feste Testlängen. Neue Läufe lassen die Testlänge standardmäßig vom Learner wählen. |
| Bewertung | Frische Panels verwenden getrennte Seeds. Development-Bewertungen sind diagnostisch. Der Hauptwert ist der Mittelwert des vollständigen Fresh-Panels; frühere Fixed- und IQM-Verfahren behalten ihren ursprünglichen Vertrag. |

Für einen Vergleich die aufgelösten Rezepte und die tatsächlich ausgeführten
Bedingungen heranziehen.

## Evaluation environment

A separate evaluation runs on the simulator the policy learned with,
unless `evaluation.simulator` names the other one; see
[SETUP.md](../SETUP.md#evaluation-environment).

## Wo die Evidenz liegt

Der gemeinsame Installationspfad enthält `.runs/<game>/<run-id>/`, unabhängig
vom Entwicklungsworktree. Für autonome Läufe sind besonders wichtig:

```text
<run-id>/
  recipe.json                 aufgelöster Vertrag
  reservation.json            Quellpaket, Laufidentität und Reservierung
  capsule-manifest.json       ursprüngliche öffentliche Exportdateien
  capsule/                    Arbeitsraum und Mailbox des Learners
  private/
    runtime-before.json       erfasste Laufzeitidentität
    status.json               aktueller/terminaler Status
    result.json               Lernabschluss und Budget
    failure.json              im Fehlerfall
    frozen/
      policy.py               ausführbare eingefrorene Quelle
      policy-sources/         lesbare Originalquellen
      policy-manifest.json    Dateihashes
      freeze.json             Herkunft und Abschluss
```

Weitere private Historien, Job- und Backendartefakte werden während der Arbeit
angelegt. Die separate Evaluation besitzt ihr eigenes Verzeichnis mit
`evaluation.json`, `recipe.json`, `reservation.json` und privaten Ergebnissen.
Ein Lernstatus `completed` allein sagt daher noch nichts über einen unabhängigen
Score. Registry und Laufartefakte sind maßgeblich, nicht eine nachträglich
handgeschriebene Übersicht.

**Quellen:** [Runtime](../../src/jaxatari_harness/environments/runtime.py),
[Broker](../../src/jaxatari_harness/broker.py),
[Testjobs](../../src/jaxatari_harness/capabilities/evaluations.py),
[Projektion](../../src/jaxatari_harness/capabilities/information.py),
[Panels](../../src/jaxatari_harness/contracts/panels.py),
[Registry](../../src/jaxatari_harness/storage.py),
[Abschluss](../../src/jaxatari_harness/autonomous.py),
[Bewertung](../../src/jaxatari_harness/assessments.py),
[Scoring](../../src/jaxatari_harness/scoring.py).

Weiter: [Betrieb](05-betrieb.md).
