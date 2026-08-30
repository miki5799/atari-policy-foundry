# ALE symbolic-policy blueprint

A workspace for discovering symbolic policies in ALE from object observations.

It is built around one finding from a completed Seaquest run: **progress is
bottlenecked on acquiring the game's rules, not on policy search or policy
representation.** So it supplies instruments for falsifying a world model, and
deliberately supplies no policy scaffolding, no planner, no learner and no
transfer pipeline. Those are the scientific variables.

Read `AGENT_START.md`. It states the goal and four constraints; everything else
in it is a note, not an instruction.

## Layout

```
arcade/                 substrate. game-agnostic
  contracts.py            observation / policy / regime types
  object_env.py           ArtifactEnvironment | ProbeEnvironment (clone split)
  life.py                 verified death detection and impact attribution
  probes.py               the science API
  frames.py               raw frame dumps
  forensics.py            death collection and classification
  measure.py              episodes, counters, paired comparison, noise floor
  compare.py              panel and ablation runner
  promote.py              freeze / validate / rotate gate for held-out results
  audit.py                static capability audit for reported artifacts
  mechanics.py            linter for MECHANICS.md
games/<game>.json       PERSISTS. env id, protocol constants, frozen panels
manuals/<game>.md       the only game-specific input a session starts with
knowledge/<game>/
  MECHANICS.md          PERSISTS. the world model; the main inheritance
  JOURNAL.md            session-scoped; git holds the detail
policies/<name>.py      PERSISTS. artifacts; must pass `arcade.audit`
frozen/                 PERSISTS. freeze records and burnt-panel state
out/                    results. regenerable
examples/               a worked MECHANICS.md, for format only
```

## Quick start

```bash
python -m arcade.promote status --game seaquest

python - <<'EOF'
from arcade.probes import Probe
with Probe("seaquest", seed=0, sticky=0.0) as p:
    p.wait_for_control()
    for e in p.action_effects(repeat=8):
        if e.controls: print(e)
EOF

python -m arcade.compare --game seaquest --policy policies/example_reflex.py
python -m arcade.mechanics knowledge/<game>/MECHANICS.md
python -m pytest -q arcade/tests
```

## Adding a game

Drop a `games/<name>.json` and a `manuals/<name>.md` next to the others, and
create `knowledge/<name>/` from `knowledge/_template/`. Anything with an OCAtari
RAM extractor works; `arcade` contains no game-specific code.

## What the substrate enforces

- `ArtifactEnvironment` has no clone/restore and no `ram()`, and `arcade.audit`
  rejects an artifact that imports the probe layer or touches `telemetry()`.
- `arcade.compare` refuses held-out seeds.
- `arcade.promote validate` refuses an artifact that is not frozen byte-for-byte,
  and refuses a panel that has already been burnt.
