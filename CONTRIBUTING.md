# Contributing

Develop on a short-lived branch from `main`. Changes to what a learner can see,
what it can do, its budget or its evaluation protocol affect the experiment.
Describe those changes and identify which runs use the new conditions.

## Find the implementation

| To change | Start here |
|---|---|
| Recipe fields, defaults and valid combinations | [Configuration compiler](src/jaxatari_harness/configuration.py) |
| Learner access and instructions | [Broker operations](src/jaxatari_harness/tool_offers.py), [capsule generation](src/jaxatari_harness/capsules.py), [study prompts](src/jaxatari_harness/study_prompts.py) |
| Game observations or actions | [Environment bindings](src/jaxatari_harness/environments/) and [game metadata, public manuals and schemas](configs/games/) |
| Learner integrations | [Backends](src/jaxatari_harness/backends/) |
| Frame accounting and test results | [Broker](src/jaxatari_harness/broker.py) and [capabilities](src/jaxatari_harness/capabilities/) |
| Run lifecycle and evaluation | [Launcher](src/jaxatari_harness/launcher.py), [assessment](src/jaxatari_harness/assessments.py) and [scoring](src/jaxatari_harness/scoring.py) |

## Check a change

Install the locked development environment with `uv sync --locked`. The
synthetic suite covers frame accounting, scoring, learner visibility and other
behaviour that can silently affect research results. From the repository root:

```sh
(cd tests/consolidation && PYTHONPATH=../../src:. ../../.venv/bin/python -m unittest discover)
```

The launcher uses committed local `main` by default, even from a worktree. To
inspect a change to the framework on your branch, commit it first, then run:

```sh
.venv/bin/python tools/run.py --commit HEAD inspect configs/runs/seaquest-free.json
```

Write maintained documentation in English. Describe the current method in the
[framework guide](docs/framework/README.md), installation requirements in
[setup](docs/SETUP.md) and storage conventions in [run storage](docs/RUN_STORAGE.md).
Keep study-specific methods and findings with the [research records](research/README.md).
