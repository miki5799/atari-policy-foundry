# Branch map

**Historical Foundry branches are published under the same names.** New local
maintenance successors are published only when explicitly requested. `main` is
the canonical coordination and overview branch in every clone.

On the designated local installation, the main repository directory checks out
`main`. The former `coordination-main-v42` worktree is retained detached with
its unrelated working state; the historical
`maintenance/jaxatari-system-assets-20260928` branch remains unchanged.
[Project-entry record](research/jaxatari/coordination/project-entry-20261019/RESULT.md).

| Branch family | Role | Where to continue |
|---|---|---|
| `main` | Current coordination, overview, result artifacts and evidence routing | Documentation or coordination branch from `main` |
| Versioned scaffold and game branches | Full implementation histories with their own contracts | Matching version, pinned tip, new `work/<topic>` branch |
| `analysis/`, `eval/`, `research/`, `run/`, `validate/`, `feat/`, `maintenance/` | Topic-specific code, diagnostics and records | Relevant topic branch; current coordination first |
| `source/` | Retained original source histories | Separate imports; no automatic synchronization |
| `publication/` | Earlier publication preparation | Current overview changes belong on `main` |
| `history/`, `history-local/` | Immutable dated branch and working-state snapshots | New branch from a selected historical tip |

`history-local/` records an earlier export decision. These refs are now also
published privately. Historical manifests retain their original dates and scope.

## Common entry points

The local `recipe-simplification` branch retains the proposed run/evaluation
configuration simplification (`abd39252`, complete snapshot `af46c937`). It is
kept off main at the user's request while the profile abstraction is reviewed;
no production route was activated. Continue that work on this branch.

| Work | Published branch | Reading guide |
|---|---|---|
| Reviewed system-identification tools | [`v412-20m-three-bindings-20261007`](https://github.com/miki5799/atari-policy-foundry/tree/v412-20m-three-bindings-20261007) | [v4.1.2-20M](implementations/jaxatari-v412-20m/README.md) |
| Reviewed A3.2 | [`jaxatari-baseline-A3.2`](https://github.com/miki5799/atari-policy-foundry/tree/jaxatari-baseline-A3.2) | [A3.2](implementations/baseline-a32/README.md) |
| Supported local run starts | Local `work/run-storage-{standard,foundation,information}-20261019` successors | [Pinned dispatcher and storage contract](docs/RUN_STORAGE.md); original research families remain separate |
| Montezuma diagnosis | [`eval/montezuma-jax-transfer-20260924`](https://github.com/miki5799/atari-policy-foundry/tree/eval%2Fmontezuma-jax-transfer-20260924) | [Diagnostic overview](results/montezumarevenge/README.md) |
| Evaluator analysis | [`analysis/v412-20m-evaluator-20261005`](https://github.com/miki5799/atari-policy-foundry/tree/analysis%2Fv412-20m-evaluator-20261005) | Branch analysis records |
| Current dashboard | Adjacent `dashboard-atari-learner`, local `work/run-storage-migration-20261019` | [Shared catalog and current local service](docs/RUN_STORAGE.md); historical Foundry dashboard branch remains a source snapshot |

PROJECT_STATE and the specific run contract determine the correct base.
The [history index](archive/README.md) preserves exact pre-consolidation states.
