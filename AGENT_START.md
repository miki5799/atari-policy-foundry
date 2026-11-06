# Start a session

Use the primary installation on `main`. Read [PROJECT_STATE.md](PROJECT_STATE.md)
and [AGENTS.md](AGENTS.md), then only records relevant to the task.

## Normal development

1. Add or adjust a trusted game binding/projection under
   `src/jaxatari_harness/environments/` and register metadata in
   `configs/games/<game>/game.json` (`runtime_class`, `title`, `native_variation`).
   Put its public `GAME.md` and `SCHEMA.md` in that game directory once.
2. Reuse a method from `configs/methods/`; change shared core/templates only
   when needed. A new game needs no scaffold copy, profile registration or route.
3. Run the essential affected checks and commit the implementation to local main.
4. Write a small config, usually just game plus the nondefault method/conditions.
5. Inspect or export it; start only with authorization for the actual experiment.

```sh
python3 tools/run.py methods
python3 tools/run.py inspect configs/runs/frostbite-a32.json
python3 tools/run.py export configs/runs/frostbite-a32.json /tmp/frostbite-capsule
# Starts an actual learner and its configured evaluation:
python3 tools/run.py start configs/runs/frostbite-a32.json
```

Inspection/export do not reserve seeds, import a game or call a model. They do
create/reuse the small immutable source snapshot of committed local main.
Uncommitted edits and another checked-out branch are excluded. To exercise
uncommitted compiler changes, use local unit tests; the public CLI deliberately
continues to select committed main.

The framework uses the installation interpreter and the selected backend on PATH.
`--python`, `--learner`, `--learner-auth-home` (Codex) and `--auth-file`
(OpenCode/search) are optional operational overrides. Existing qualified backend
version/model restrictions still apply. Framework sources and each learner's
private context remain separate.

The launcher generates an ID, reserves in the existing registry, composes the
capsule, learns, freezes and optionally evaluates. Each run keeps the exact
resolved recipe and source identity. For deliberate scheduling, `reserve CONFIG`
and `execute RUN_DIRECTORY` use the same lifecycle. They do not resume a previous
attempt. Final evaluation is also separately available through `tools/evaluate.py`.

Read [configuration](docs/RUN_CONFIGURATION.md), [supported conditions](docs/SUPPORTED_CONDITIONS.md)
and [storage/source selection](docs/RUN_STORAGE.md) for the few remaining choices.
An explicit alternative source tag uses `tools/run.py --package TAG ...`; normal
starts require no package-management step.

## Research and historical evidence

Studies group configurations/results outside the runtime. Existing runs and
analyses are exploratory evidence for ideas, not established scientific comparisons.
The [results](results/README.md), [research records](research/jaxatari/) and dated
source selections keep their original scope. Historical launch descriptions and
old installed routes do not authorize or select new starts.

Never initialize an absent authoritative registry. Preserve failed reservations,
active processes and immutable historical branches/source manifests. Independent
learners receive only their sanitized capsule and budget, without project history,
findings or coordination context. Execution is limited to the designated local
research machine; other clones are for review/development.
