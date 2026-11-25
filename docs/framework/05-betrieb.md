# Betrieb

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
python3 tools/run.py package mein-paket --commit "$(git rev-parse HEAD)"
python3 tools/run.py --package mein-paket offers
python3 tools/run.py --package mein-paket inspect docs/framework/beispiele/free.json
python3 tools/run.py --package mein-paket export docs/framework/beispiele/free.json /tmp/seaquest-capsule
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

Nach bewusster Auswahl von Forschungsbedingung, Budget und Laufidentität:

```sh
python3 tools/run.py --package mein-paket reserve docs/framework/beispiele/free.json --run-id seaquest-beispiel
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
[Radix](07-radix-learner.md) nimmt keine Executable an und verwendet den
reservierten Python-Interpreter. Run-IDs sind 3–80 Zeichen lang, beginnen mit
einem kleinen Buchstaben oder einer Ziffer und enthalten nur diese sowie `-`.

Reservierungen binden Quelle, Rezept und Executables. `execute` ist kein
allgemeines Resume: Bereits gestartete Capsules/private Verzeichnisse werden
nicht als frischer Lauf übernommen. Fehlerclaims bleiben erhalten. Ein neuer
Versuch braucht eine ausdrückliche neue Laufidentität und passende Reservierung.

## Separate Evaluation

```sh
python3 tools/evaluate.py --package mein-paket inspect docs/framework/beispiele/evaluation.json
python3 tools/evaluate.py --package mein-paket reserve docs/framework/beispiele/evaluation.json --run /ABSOLUTER/PFAD/ZUM/LERNLAUF --evaluation-id seaquest-beispiel-eval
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

[Run-Speicherung und Quellauswahl](../RUN_STORAGE.md) beschreiben Registry,
Archivierung und gemeinsame Artefakte im Detail.

**Quellen:** [run.py](../../tools/run.py), [evaluate.py](../../tools/evaluate.py),
[Dispatcher](../../src/jaxatari_harness/launcher.py),
[Quellpakete](../../src/jaxatari_harness/runtime_package.py),
[Reservierung](../../src/jaxatari_harness/preparation.py),
[Policyisolation](../../src/jaxatari_harness/policies/policy_process.py).

Weiter: [Codekarte](06-codekarte.md).
