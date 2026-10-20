# Aktuelle Forschungsverfahren im gemeinsamen Kern

Seit 20. Oktober 2026 liegen Implementierung und Profile auf `main` unter
`src/jaxatari_harness/` und `configs/scaffolds/`. Der Standardstarter führt die
saubere installierte Version `ee4e6b104ac7847b9aa736435be2a7ac457ca6a6` aus. Diese fünf Verfahren sind der aktuelle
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
