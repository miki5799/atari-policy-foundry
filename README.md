# ALE symbolic-policy monorepo

One repository, one substrate, one directory per Atari environment. Learning
happens here for every supported environment; a run is a git branch.

This mirror also contains carefully imported capability frontiers from earlier
workspaces. Read `PORTING.md` before comparing an imported result with a
policy in this repository: original evidence and the fidelity of a port are
recorded separately.

Built around one finding from a completed Seaquest run: **progress is
bottlenecked on acquiring the game's rules, not on policy search or policy
representation.** So `arcade/` supplies instruments for falsifying a world model
and deliberately supplies no policy scaffolding, no planner, no learner and no
transfer pipeline. Those are the scientific variables.

Read `AGENT_START.md`.

## Layout

```
AGENT_START.md          global instructions — what a session reads first
RUN_PROMPT.md           the prompt that starts a session
LESSONS.md              cross-environment mechanism classes. capped at 25 lines
arcade/                 substrate. environment-agnostic, shared by every env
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
  newenv.py               scaffold and smoke-test an environment
  tests/                  seven fast checks on the substrate's own properties
envs/
  _template/            copied by `arcade.newenv`
  <env>/
    game.json             env id, frameskip, sticky, frozen seed panels
    MANUAL.md             the game's own text. the only env-specific input
    MECHANICS.md          the world model. persists across runs
    JOURNAL.md            one run. header pins the base commit
    policies/             artifacts. must pass `arcade.audit`
    tools/                env-specific scratch; promote to arcade/ on second use
    frozen/               freeze records and burnt-panel state
    out/                  results. `*.summary.json` is tracked, bulk is not
```

Everything a run produces lands under exactly one `envs/<env>/`, plus whatever
it deliberately changes in `arcade/`. A diff that touches two environment
directories is a mistake you can see.

## A run is a branch

```
main                       accumulated state; always the base
run/<env>/<date>-<slug>    one learning session
result/<env>/<date>        tag on the merge commit
```

Branch from `main`, work, merge the durable artifacts back. Inheritance flows
through `main`; peer runs are invisible to each other. Pin the base commit in
the JOURNAL header, because two runs a month apart met different substrates.

For a cold start, branch from a `pristine/<env>` tag instead of `main` — same
mechanism, no flag. `pristine/seaquest` is the commit before Seaquest's learned
state was added.

If the branch rule should be enforced rather than trusted, start the run in
`git clone --depth 1 --single-branch --branch main .` — other branches are then
physically absent, and merging back is a `git fetch` from the clone.

## Adding an environment

```bash
python -m arcade.newenv frostbite --ocatari Frostbite   # scaffold + check
# write envs/frostbite/MANUAL.md by hand
python -m arcade.newenv frostbite --check
```

The check is the point: it runs a random policy, reports the action set and the
object categories that appear, and verifies clone/restore is continuation-exact
under sticky actions. An environment whose config has never been run is a config
that does not work.

## Quick start

```bash
python -m arcade.newenv --all             # every env still runs
python -m pytest -q arcade/tests
python -m arcade.promote status --game seaquest
python -m arcade.compare --game seaquest --policy envs/seaquest/policies/lane_planner.py
python -m arcade.mechanics envs/seaquest/MECHANICS.md
```

## What the substrate enforces

- `ArtifactEnvironment` has no clone/restore and no `ram()`, and `arcade.audit`
  rejects an artifact that imports the probe layer or touches `telemetry()`.
- `arcade.compare` refuses held-out seeds.
- `arcade.promote validate` refuses an artifact that is not frozen byte-for-byte,
  and refuses a panel that has already been burnt.
