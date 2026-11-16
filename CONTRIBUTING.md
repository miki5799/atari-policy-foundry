# Working together

[PROJECT_STATE.md](PROJECT_STATE.md) is the coordination entry point. Use a
branch from `main` for common-core development. For a historical policy or
runtime, start from the matching implementation, pin its commit and record the
inherited contract. The two original foundries remain separate. The
[archive note](archive/README.md) describes what was removed from the branch
set, and [implementation snapshots](implementations/README.md) provide two small
source selections for review.

## Develop and inspect

1. For a new game, add a trusted binding under
   `src/jaxatari_harness/environments/` and metadata, a public manual and an
   observation schema under `configs/games/<game>/`.
2. Describe the experiment with a small recipe. Inspect the resolved conditions
   and export the capsule before reserving a run.
3. Run the checks relevant to your change and commit. The launcher selects
   committed local `main` by default. To inspect a candidate from a different
   branch, select its committed source explicitly.

The synthetic tests in `tests/consolidation/` guard what a run measures and what
a learner may see: the run contract and permissions, information projection,
start and frame accounting, the budget ledger, freeze and scoring. Run them with
the locked environment ([setup](docs/SETUP.md)):
`cd tests/consolidation && PYTHONPATH=../../src:. ../../.venv/bin/python -m unittest discover`.
Add a test only for such a guarantee, not for operational tooling.

New documents and significant updates are written in English, also where they
stand beside German text. The German framework guide is not translated for now.

The [framework guide](docs/framework/README.md) explains the research conditions
and links to the [code map](docs/framework/06-codekarte.md) and
[porting instructions](docs/framework/05-betrieb-und-portierung.md).
[Run storage](docs/RUN_STORAGE.md) covers source selection, scheduling and local
artifacts. The adjacent dashboard repository owns the dashboard and its work plan.

## Coordinate experiments

Use the designated research machine for authorized runs; evaluation episodes
may run on a GitHub-hosted runner with `tools/evaluate.py … --remote RUNNER`
([remote evaluation](docs/SETUP.md#remote-evaluation-github-actions)). Seeds come only from
the shared run registry; reserve before execution, and record source, sensor, data, evaluator and runtime
identities. Independent learners receive only their fresh capsule and budget.
For an explicitly requested policy continuation, record the inherited policy and
evidence, incremental budget and separate final validation before execution.
The historical discovery protocol is available at
`research/reproducible-discovery-2026-09-07:research/discovery/OPERATIONS.md`.

## Share completed work

Keep exact source and result identities with the relevant artifacts. Retain raw
evidence in the shared run store and export essential artifacts under
[results](results/README.md). Update the coordination pointer and consumption
ledger when the work changes them. Publish only when explicitly requested. The
[synchronization helper](tools/README.md) checks branch coverage without
force-pushing or deleting remote refs.
