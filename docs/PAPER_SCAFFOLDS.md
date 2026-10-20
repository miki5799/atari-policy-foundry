# Aktuelle Forschungsverfahren im gemeinsamen Kern

Seit 20. Oktober 2026 liegen Implementierung und Profile auf `main` unter
`src/jaxatari_harness/` und `configs/scaffolds/`. Der Standardstarter führt die
saubere installierte Version `397cb59ffe9e809e841400998f7707bdec0efa1b` aus. Diese fünf Verfahren sind der aktuelle
Forschungsumfang, keine kanonische Festlegung aller zukünftigen Methoden.

| Kurzname | Verfahren |
|---|---|
| autonomous-blind | Autonom, kein Leistungsfeedback |
| autonomous-scalar | Autonom, skalares Feedback |
| autonomous-trajectory | Autonom, Leistungsfeedback und eigene History |
| search-independent | Vier unabhängige Kandidaten, externe Auswahl |
| search-revision | Vier Kandidaten mit eigener vorheriger Policy und Feedback |

Alle aktuellen Profile verwenden King Kong und GPT-6.1-Sol/xhigh. Exakte Budgets,
Werkzeuge, Auswahl- und Finalregeln stehen im aufgelösten Rezept:

```sh
python3 tools/run_scaffold.py paper --profiles
python3 tools/run_scaffold.py paper inspect autonomous-trajectory --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py paper start --help
```

Ein vollständiger Start auf der bezeichneten Forschungsmaschine:

```sh
python3 tools/run_scaffold.py paper start autonomous-trajectory \
  --run-id kingkong-trajectory-UNIQUE-ID \
  --model gpt-6.1-sol --reasoning-effort xhigh \
  --learner /Users/mikaelhailu/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex \
  --python /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python \
  --learner-auth-home /Users/mikaelhailu/.codex
```

`UNIQUE-ID` vor dem Start ersetzen. Für Search `search-independent` oder
`search-revision` wählen und statt `--learner-auth-home` die Option
`--auth-file /Users/mikaelhailu/.codex/auth.json` verwenden. Authentifizierungsdaten
gehören weder in Git noch in öffentliche Exporte. `core` ist derselbe Einstieg.

`start` reserviert atomar, bereitet die Capsule vor, lernt, wählt die Policy,
evaluiert auf separaten reservierten Starts und schließt ab. `reserve` und
`execute <absoluter Runpfad>` trennen Vorbereitung und Ausführung bei Bedarf;
`execute` ist keine allgemeine Wiederaufnahme abgeschlossener Runs.
Der frühere `paper --recipe`-Aufruf ist kein aktueller Standardbefehl mehr.

Runs liegen ausschließlich in der gemeinsamen `.runs/<spiel>/<run-id>/`-Ablage.
`run.json`, `config.json`, `private/status.json`, `private/result.json` und
Katalogverweise bilden den Überblick; der ausgewählte Policy-Verweis wird vom
Metadatenadapter veröffentlicht. Bulk-JSON/JSONL wird erst nach bestätigtem Ende
der eigenen Schreiber verlustfrei komprimiert und geprüft. Kleine Metadaten
bleiben lesbar. Abschlussfehler und wissenschaftliches Ergebnis sind getrennt.

Die drei `qualification-*`-Profile sind explizit technische Kleinstläufe mit
reduzierten Budgets, keine Paperbedingungen. Andere Entwicklungsprofile im
Resolver sind ohne gesonderte Aufnahme in die installierte Zulassungsliste
nicht produktiv startbar. Historische `search-information`-/Foundation-/Backend-
Varianten behalten ihre bisherigen Pins und sind keine nachträglich vereinheitlichten
Methoden. Ihre Daten bleiben über die vorhandenen Leser zugänglich.

[Abnahme](RESEARCH_ENVIRONMENT_ACCEPTANCE.md) ·
[Echte Pfadnachweise](../research/jaxatari/coordination/core-qualification-20261020/README.md) ·
[Speicherung](RUN_STORAGE.md)

## Explorative Experimentgestaltung —20.Oktober2026

Sechs ausdrücklich zugelassene Nachfolger heißen
`study-experiment-{free,rollout}-{kangaroo,donkeykong,kingkong}-v1` (Klammern
vor Aufruf auflösen). Sie verwenden in beiden Armen den isolierten A3.2-Kontext.
Free behält freie Interaktionen und Evaluationslängen; rollout erlaubt nur
synchrone25K-Decision-Rollouts und abgeschlossene eigene Histories.
1M Lernframes/7200s,20 frische Finalstarts/800K Frames. Die erste Kohorte
ist über die endliche Studienqueue bereits gestartet; keine doppelten Starts.
Die fünf oben aufgeführten Paperverfahren behalten ihre jeweiligen Verträge.
[Studienvertrag](../research/jaxatari/studies/experiment-design-v1/STUDY.md) und
[Startbeleg](../research/jaxatari/studies/experiment-design-v1/LAUNCH.json).

## Deterministisches Kangaroo: neue Starts

Für künftige deterministische Kangaroo-Läufe gelten ein Finaldurchlauf und ein
wiederverwendbarer Entwicklungsstart `[0]`, ohne seedbasierte Generalisierungs-
oder Pflichtvalidierungsfolds. Sticky Actions und Start-NOOPs sind deaktiviert.
Der Final-Seed bleibt nur für die Registry-Buchführung reserviert. Das Ergebnis
misst Leistung auf dem deterministischen Start, keine Seedgeneralisierung.

```sh
python3 tools/run_scaffold.py kangaroo inspect kangaroo --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py kangaroo inspect kangaroo-free --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py kangaroo inspect kangaroo-rollout --model gpt-6.1-sol --reasoning-effort xhigh
```

`kangaroo` ist der freie A3.2-Nachfolger; `kangaroo-free` und `kangaroo-rollout`
sind neue Versionen der beiden Interaktionsbedingungen. Für Start/Reservierung
dieselben expliziten Modell-, Lauf-ID-, Learner- und Python-Argumente wie oben
verwenden. Separat reservierte Nachfolger mit der Familie `kangaroo execute`
starten. Die alten Kangaroo-Studiennamen bei `core`/`paper inspect|reserve|start`
werden auf diese Nachfolger geleitet. Die bereits reservierte sechsteilige
Studienkohorte führt weiterhin ihre ursprünglichen 20 Finalepisoden und Folds
aus; ihre Queue, Quellpins und Resultate bleiben unverändert. Varianten mit
Sticky Actions oder zufälligen Start-NOOPs behalten ihre bisherigen Regeln.

[Änderung und Prüfbelege](../research/jaxatari/coordination/kangaroo-deterministic-20261020/README.md).

## Deterministisches Donkey Kong: neue Starts

Analog zu Kangaroo: ein wiederverwendbarer Entwicklungsstart `[0]`, keine
seedbasierten Generalisierungs-/Pflichtvalidierungsfolds und ein Finaldurchlauf
mit unveränderter800K-Frame-Grenze. Sticky Actions und Start-NOOPs bleiben aus.
Der reservierte Final-Seed dient ausschließlich der Buchführung.

```sh
python3 tools/run_scaffold.py donkeykong inspect donkeykong --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py donkeykong inspect donkeykong-free --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py donkeykong inspect donkeykong-rollout --model gpt-6.1-sol --reasoning-effort xhigh
```

Neue `core`/`paper inspect|reserve|start`-Aufrufe mit alten Donkey-Kong-Studiennamen
wählen die versionierten Nachfolger. Für separat reservierte Nachfolger
`donkeykong execute <Runpfad>` verwenden. Bestehende Experimente, Reservierungen,
Ergebnisse und deren ursprüngliche20 Finalepisoden/Folds bleiben unverändert.
[Änderung und Prüfbelege](../research/jaxatari/coordination/donkeykong-deterministic-20261020/README.md).

## Deterministisches Pong: neue Starts

Vier versionierte Nachfolger verwenden Entwicklungsstart `[0]`, keine
seedbasierten Generalisierungs-/Pflichtvalidierungsfolds und einen Finaldurchlauf
mit unveränderter800K-Frame-Grenze. Sticky Actions und Start-NOOPs sind aus.
Der reservierte Final-Seed dient ausschließlich der Buchführung.

```sh
python3 tools/run_scaffold.py pong inspect pong --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py pong inspect pong-instruments --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py pong inspect pong-discovery --model gpt-6.1-sol --reasoning-effort xhigh
python3 tools/run_scaffold.py pong inspect pong-hypotheses --model gpt-6.1-sol --reasoning-effort xhigh
```

Die Aliase erhalten v4.2/v4.1.2/v4.1.3/v4.1.4 mit ihren jeweiligen APIs.
Neue core/paper inspect/reserve/start-Aufrufe mit den vier alten deterministischen
Pong-Profilnamen wählen ihre Nachfolger. Separat reservierte Nachfolger mit
`pong execute <Runpfad>` starten. Bestehende Experimente/Reservierungen/Ergebnisse
sowie Varianten mit Sticky Actions oder zufälligen Start-NOOPs bleiben unverändert.
[Änderung und Prüfbelege](../research/jaxatari/coordination/pong-deterministic-20261020/README.md).
