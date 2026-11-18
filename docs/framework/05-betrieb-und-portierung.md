# Betrieb und erste Portierung

```mermaid
flowchart TD
    C[tools/run.py] --> X{Quellauswahl}
    X -->|Standard| M[Commit von lokalem main]
    X -->|Explizites Paket| T[Festes Paket mit Tag]
    X -->|execute| R[Paket der Reservierung]
    M --> P[Unveränderliches Quellpaket]
    T --> P
    R --> P
    P --> I[Konfiguration interpretieren]
    I --> O[Inspect oder Export]
    I --> S[Reservieren und ausführen]
```

## Zuerst die tatsächlich ausgeführte Quelle bestimmen

Der Starter wechselt vor der Interpretation eines Rezepts in ein unveränderliches
Quellpaket. Standard ist der Commit von lokalem `main`. Das Aufrufen von
`tools/run.py` in einem anderen Worktree wählt dessen Änderungen **nicht**
automatisch aus. Auch `inspect` und `export` laufen durch diese Quellauswahl.
`execute` verwendet das Paket der vorhandenen Reservierung.

Für die bewusste lokale Auswahl eines anderen Quellstands den gewünschten
Commit zuerst im entsprechenden Worktree prüfen. Das folgende Beispiel
registriert den aktuellen Commit dieses Worktrees unter einem festen Tag:

```sh
python3 tools/run.py package redesign-pilot --commit "$(git rev-parse HEAD)"
python3 tools/run.py --package redesign-pilot offers
python3 tools/run.py --package redesign-pilot inspect docs/framework/beispiele/free.json
python3 tools/run.py --package redesign-pilot export docs/framework/beispiele/free.json /tmp/seaquest-redesign-capsule
```

Diese Befehle sind Anleitungen, keine im Rahmen dieser Dokumentation erfolgte
Installation. `package` erzeugt eine lokale feste Paketauswahl; es publiziert
keinen Git-Branch ins Internet. Das Exportziel muss neu sein. Inspect/Export
reservieren keinen Run und starten weder Learner noch Simulator. Das Quellpaket
enthält den ausführbaren Kern und Ressourcen, nicht diese Dokumentation oder
die Beispielrezepte; die Konfigurationsdateien werden als externe Eingaben gelesen.

## Voraussetzungen für reale Ausführung

Die vorhandene gemeinsame Installation muss verfügbar sein: Registry, die mit
`uv sync --locked` erzeugte Umgebung, installierte Sprite-Assets sowie
Learnerexecutable und Authentifizierung. Das Paket liefert diese externen
Bestandteile nicht mit. Installation, sprite assets and the setup check are
described in [SETUP.md](../SETUP.md).

Der Policyworker verlangt macOS Seatbelt (`sandbox-exec`) oder x86-64-Linux
mit Landlock und seccomp; auf anderen Systemen wird er abgelehnt, es gibt
keinen ungeschützten Fallback (siehe [SETUP.md](../SETUP.md#policy-isolation)). Ein erfolgreicher Konfigurationsexport
auf einem anderen System belegt deshalb keine dortige Ausführbarkeit.
Die Pythonauswahl muss den passenden Interpreter verwenden; ein aufgelöster
Venv-Symlink ist nicht generell dasselbe wie der Venv-Pfad.

## Reservieren und starten

Das [Pilotrezept](beispiele/portierung-pilot.json) macht den technischen Umfang
explizit: 600 Sekunden Lernzeit, 50.000 Lernframes, zwei feste Train-Starts,
keine Validation und feste 12.000-Frame-Tests. Die
[Pilotevaluation](beispiele/portierung-pilot-evaluation.json) bewertet danach
zwei frische 12.000-Frame-Episoden. Es ist ein Beispiel für eine kleine
Funktionsqualifikation, keine wissenschaftlich aussagekräftige Vergleichsstudie.
Die Evaluation ist ein separater Aufwand zusätzlich zum Lernbudget. Auch dieses
Rezept garantiert nicht, dass ein Learner in der Zeit eine gültige Policy abgibt.

Nach bewusster Auswahl von Forschungsbedingung, Budget und Laufidentität:

```sh
python3 tools/run.py --package redesign-pilot reserve docs/framework/beispiele/portierung-pilot.json --run-id seaquest-redesign-pilot
# Der vorherige Befehl gibt das verbindliche Run-Verzeichnis aus.
python3 tools/run.py execute /ABSOLUTER/PFAD/ZUM/RUN
```

Alternativ verbindet `start` Reservierung und Ausführung. `--learner` wählt die
Executable, `--python` den Simulator-/Evaluatorinterpreter, `--auth-file`
Authentifizierung für OpenCode oder externe Suche, `--learner-auth-home` die
Foundation-Authentifizierungsumgebung. Ohne `--learner` verwendet Codex die
gepinnte Projektinstallation in `.local/codex/` der Installationswurzel
(`scripts/install_codex.sh`, derzeit 0.160.0), nie eine Codex-Executable im `PATH`
oder die der Desktop-App; OpenCode wird über den Backendnamen im `PATH` gefunden.
[Custom](07-custom-learner.md) nimmt keine Executable an und verwendet den
reservierten Python-Interpreter. Run-IDs sind 3–80 Zeichen lang, beginnen mit
einem kleinen Buchstaben oder einer Ziffer und enthalten nur diese sowie `-`.

Reservierungen binden Quelle, Rezept und Executables. `execute` ist kein
allgemeines Resume: Bereits gestartete Capsules/private Verzeichnisse werden
nicht als frischer Lauf übernommen. Fehlerclaims bleiben erhalten. Ein neuer
Versuch braucht eine ausdrückliche neue Laufidentität und passende Reservierung.

## Separate Evaluation

```sh
python3 tools/evaluate.py --package redesign-pilot inspect docs/framework/beispiele/evaluation.json
python3 tools/evaluate.py --package redesign-pilot reserve docs/framework/beispiele/evaluation.json --run /ABSOLUTER/PFAD/ZUM/LERNLAUF --evaluation-id seaquest-redesign-eval
python3 tools/evaluate.py execute /ABSOLUTER/PFAD/ZUR/EVALUATION
```

Auch hier gibt es `start` als Kombination. Mit `--remote ubuntu-24.04` oder
`--remote macos-15` spielen `start` und `execute` die Episoden auf einem
GitHub-Runner; Reservierung, Seeds und Ergebnis bleiben lokal
([Remote-Evaluation](../SETUP.md#remote-evaluation-github-actions)). Bewertet wird die überprüfte
Freezequelle des Elternlaufs. `tools/evaluate.py incomplete` listet Evaluationen
ohne offiziellen Score (fehlgeschlagen, abgebrochen oder `completed_with_limitations`)
mit dem Befehl, der dasselbe reservierte Panel erneut spielt. Eine separate Evaluation ist kein nachträglicher
Lernerfolg und keine Policyänderung. Ihre Startverteilung muss zum Erkenntnisziel
passen: frische Starts für neue Messungen, Development nur für entsprechend
gekennzeichnete Diagnostik.

## Eine erste Portierung in fünf Schritten

1. **Eine konkrete Forschungsbedingung auswählen.** Festhalten: Beobachtungszugang,
   Werkzeuge, Gedächtnis-/Checkpointrechte, Starts, Budget, Policyformat,
   Lernziel und Bewertungsregel. Keine historische Versionsbezeichnung als
   Ersatz für diese Entscheidungen verwenden.
2. **Diese Bedingung als neues Rezept ausdrücken.** Nicht darstellbare Eigenschaften
   als offene Differenz notieren. Eine Portierung darf eine solche Differenz
   bewusst akzeptieren, sollte sie aber nicht als Gleichwertigkeit ausgeben.
3. **Den exakten Kandidaten exportieren und lesen.** Stimmen die erzeugten
   Bedingungen, Werkzeuge und Instruktionen mit dem beabsichtigten Experiment
   überein? Ist die abgegebene Policy mit dem Bundlevertrag kompatibel?
4. **Den kleinsten vollständigen realen Ablauf qualifizieren.** Ein begrenzter,
   ausdrücklich beauftragter Lauf soll Backendstart, eine relevante Lernhandlung,
   Test, Abgabe, Freeze und separate Bewertung abdecken. Das ist eine betriebliche
   Qualifikation, kein Nachweis von Methodenvorteilen. Zusätzliche Achsen nur
   prüfen, wenn die ausgewählte Portierung sie tatsächlich verwendet.
5. **Erst dann die Standardroute übernehmen.** Erfolgreiche Evidenz und verbleibende
   Unterschiede festhalten, anschließend den gewählten Commit bewusst in die
   normale Quellauswahl übernehmen. Alte Evidenz behält ihre ursprüngliche Identität.

Ein geeigneter erster Fall ist ein einfaches interaktives Experiment mit genau
einem Backend und expliziter Bewertung. Falls das eigentliche nächste
Forschungsziel Checkpoints oder Hypothesen benötigt, gehören diese in den Pilot;
sie sollten nicht aus Bequemlichkeit aus der Portierung verschwinden.

## Was noch nicht allein durch diese Dokumentation entschieden ist

Der Quellstand bietet die benötigten Einstiegspunkte. Daraus folgen weder eine
abgeschlossene Livequalifikation noch eine automatische Migration beliebiger
vorhandener Runs. Auch Compilerzulässigkeit prüft nicht alle wirtschaftlichen
Fragen: Ein Budget kann für die gewünschte Anzahl kompletter Episoden zu klein
sein. Modellverfügbarkeit, Laufzeitverhalten und Forschungsäquivalenz müssen am
konkreten Portierungsfall beurteilt werden.

[Run-Speicherung und Quellauswahl](../RUN_STORAGE.md) beschreiben Registry,
Archivierung und gemeinsame Artefakte im Detail.

**Quellen:** [run.py](../../tools/run.py), [evaluate.py](../../tools/evaluate.py),
[Dispatcher](../../src/jaxatari_harness/launcher.py),
[Quellpakete](../../src/jaxatari_harness/runtime_package.py),
[Reservierung](../../src/jaxatari_harness/preparation.py),
[Policyisolation](../../src/jaxatari_harness/policies/policy_process.py).

Weiter: [Codekarte](06-codekarte.md).
