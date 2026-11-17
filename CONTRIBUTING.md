# Working together

[PROJECT_STATE.md](PROJECT_STATE.md) says what is open. Develop on a short-lived
branch from `main`.

## Develop

1. For a new game, add a trusted binding under
   `src/jaxatari_harness/environments/` and metadata, a public manual and an
   observation schema under `configs/games/<game>/`.
2. Describe the experiment with a small run config (`configs/runs/`). Inspect the
   resolved conditions with `tools/run.py inspect` before starting.
3. Run the checks relevant to your change and commit. The launcher uses committed
   local `main`.

The synthetic tests in `tests/consolidation/` guard what a run measures and what
a learner may see: the run contract and permissions, information projection,
start and frame accounting, the budget ledger, freeze and scoring. Run them with
the locked environment ([setup](docs/SETUP.md)):
`cd tests/consolidation && PYTHONPATH=../../src:. ../../.venv/bin/python -m unittest discover`.
Add a test only for such a guarantee, not for operational tooling.

New documents are written in English. The German framework guide is not
translated for now.

The [framework guide](docs/framework/README.md) explains the research conditions
and links to the [code map](docs/framework/06-codekarte.md).
[Run storage](docs/RUN_STORAGE.md) covers source selection and local artifacts.
The adjacent dashboard repository owns the dashboard.

## Historical runs

`tools/migrate_runs.py` gives runs from before the redesign the current run
format, so that `tools/evaluate.py` and the other tools read them like new runs.
Files it replaces move to `legacy/` inside the run directory.

Evaluation episodes may run on a GitHub-hosted runner with
`tools/evaluate.py … --remote RUNNER`
([remote evaluation](docs/SETUP.md#remote-evaluation-github-actions)).
