# Start a session

Start in the installation's main directory on `main`. Read
[PROJECT_STATE.md](PROJECT_STATE.md), then [AGENTS.md](AGENTS.md) and only the
records relevant to the task. Local and GitHub `main` have the same coordination
role; local maintenance commits may be unpublished.

Inspect the installed run routes without reserving or executing anything:

```sh
python3 tools/run_scaffold.py --list
python3 tools/run_scaffold.py standard --help
```

Current paper work starts with `python3 tools/run_scaffold.py paper --profiles`;
see [explicit profiles and recipes](docs/PAPER_SCAFFOLDS.md).

Use the same starter for `foundation`, `information`, `search`,
`search-information` and `native-closure`; each family has its own `--help`.
It validates and dispatches to the exact clean installed source commit.
The command's presence does not authorize a new experiment.

| Task | Starting point |
|---|---|
| Understand the project | [README.md](README.md), then the relevant result, method or manuscript guide |
| Review or consolidate work | `main`; use [BRANCHES.md](BRANCHES.md) and relevant evidence |
| Change an implementation | Its matching implementation branch or current local maintenance successor, pinned to an exact commit; use a separate worktree and working branch |
| Continue a policy or run an experiment | Local research machine only; current coordination, original run contract and authoritative local registry |
| Inspect historical work | Immutable `history/`, `history-local/` or `source/` refs and their dated contracts |
| Independent discovery | Fresh sanitized capsule from the local coordinator; no project overview or historical findings |

[CONTRIBUTING.md](CONTRIBUTING.md) explains branch changes and result publication.
[Storage routing](docs/STORAGE.md) separates shared artifacts and local state.
[Run storage and supported starts](docs/RUN_STORAGE.md) defines the shared
`.runs/` catalog, historical path resolution and installed runtime successors.
The installation's Git common directory determines the shared `.runs/` root,
registry and installed runtime, independently of the current worktree. Opening
another worktree does not create a separate run store. Older worktrees can use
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
