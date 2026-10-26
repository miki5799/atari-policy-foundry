# Start a session

Start in the installation's main directory on `main`. Read
[PROJECT_STATE.md](PROJECT_STATE.md), then [AGENTS.md](AGENTS.md) and only the
records relevant to the task. Local and GitHub `main` have the same coordination
role; local maintenance commits may be unpublished.

Inspect the installed run routes without reserving or executing anything:

```sh
python3 tools/run_scaffold.py --list
python3 tools/run_scaffold.py run inspect configs/runs/seaquest-rollout.json
```

For configuration work, start with [runs, evaluations and runtime evidence](docs/RUN_CONFIGURATION.md).
New scientific inputs have four sections: task, learner, method and budget.
Evaluation protocols are separate; studies reference evidence without owning runs.
The simplified run/evaluation routes are implemented but not installed for production.
Inspection and capsule export work locally without a reservation or game execution.

Existing paper contracts remain available through `python3 tools/run_scaffold.py paper --profiles`;
see [their explicit profiles and recipes](docs/PAPER_SCAFFOLDS.md).

Use the same starter for `foundation`, `information`, `search`,
`search-information` and `native-closure`; each family has its own `--help`.
These are retained procedure-specific interfaces, not the general configuration model.
It validates and dispatches to the configured source identity. Existing routes
use pinned checkouts; manifest-verified package support is implemented but no
production package has been selected.
The command's presence does not authorize a new experiment.

| Task | Starting point |
|---|---|
| Understand the project | [README.md](README.md), then the relevant result, method or manuscript guide |
| Review or consolidate work | `main`; use [BRANCHES.md](BRANCHES.md) and relevant evidence |
| Change an implementation | Common core: start from main; historical runtime: its matching implementation branch. Preserve unrelated work. |
| Continue a policy or run an experiment | Local research machine only; current coordination, original run contract and authoritative local registry |
| Inspect historical work | Immutable `history/`, `history-local/` or `source/` refs and their dated contracts |
| Independent discovery | Fresh sanitized capsule from the local coordinator; no project overview or historical findings |

[CONTRIBUTING.md](CONTRIBUTING.md) explains branch changes and result publication.
[Storage routing](docs/STORAGE.md) separates shared artifacts and local state.
[Run storage and supported starts](docs/RUN_STORAGE.md) defines the shared
`.runs/` catalog, historical path resolution and installed runtime successors.
For repository entry, the Git common directory identifies the shared installation.
Runtime packages receive that installation context explicitly from the starter.
Both use the same `.runs/` root and registry; neither creates a separate run store. Older worktrees can use
the installed dispatcher described in the guide without porting a scaffold.
The current common runtime is under `src/jaxatari_harness/` on main. Other older
runtime files and dated launch scripts are historical sources.
Frozen reading selections under `implementations/` are incomplete installations.

Closed histories may reside on Hugging Face. Read them through
`tools/sqlite_runs.py query` or `sqlite_archive.open_sqlite`, which download them on demand.

When starting from an older branch, carry this routing into the new working
branch. Older instructions cannot override current user scope or coordinator
authorization. Keep the original contract for a recorded continuation; do not
silently change its runtime or tools.
