# ALE symbolic-policy blueprint

A workspace for discovering symbolic policies in ALE from object observations.

It is built around one finding from a completed Seaquest run: **progress is
bottlenecked on acquiring the game's rules, not on policy search or policy
representation.** So this workspace supplies instruments for falsifying a world
model, and deliberately supplies no policy scaffolding, no planner, no learner
and no transfer pipeline. Those are the scientific variables.

The world model is built *just in time*: a three-question bootstrap, then one
rule per counterexample. Surveying the game before a policy exists is the same
mistake in a different costume.

Read `AGENT_START.md` first.

## Layout, and what survives a session

```
arcade/                 substrate. game-agnostic, stable, not yours to tune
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
knowledge/<game>/
  MECHANICS.md          PERSISTS. the world model; the main inheritance.
                        Grows with the loop; rules carry scope, exceptions and
                        anomalies, and are superseded rather than deleted
  JOURNAL.md            session-scoped. terse; git holds the detail
policies/<name>.py      PERSISTS. artifacts; must pass `arcade.audit`
frozen/                 PERSISTS. freeze records and burnt-panel state
out/                    results. regenerable
```

## Quick start

```bash
python -m arcade.promote status --game seaquest

python - <<'EOF'
from arcade.probes import Probe
with Probe("seaquest", seed=0, sticky=0.0) as p:
    p.wait_for_control()                      # games ignore input while intros play
    for e in p.action_effects(repeat=8):
        if e.controls: print(e)               # read vs_noop, not the absolute delta
EOF

python -m arcade.compare --game seaquest --policy policies/example_reflex.py
python -m arcade.mechanics knowledge/seaquest/MECHANICS.md
python -m pytest -q arcade/tests
```

## Adding a game

Drop a `games/<name>.json` next to the others. Anything with an OCAtari RAM
extractor works; `arcade` contains no game-specific code. Then create
`knowledge/<name>/` from `knowledge/_template/`.

## What the substrate refuses to let you do

- `ArtifactEnvironment` has no clone/restore and no `ram()`, and `arcade.audit`
  rejects an artifact that imports the probe layer or touches `telemetry()`.
  RAM is reachable only from `ProbeEnvironment`, for validating instruments.
- `arcade.compare` refuses held-out seeds.
- `arcade.promote validate` refuses an artifact that is not frozen byte-for-byte,
  and refuses a panel that has already been burnt.
