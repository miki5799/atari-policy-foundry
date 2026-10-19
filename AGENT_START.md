# Start a session

Read [AGENTS.md](AGENTS.md), then [PROJECT_STATE.md](PROJECT_STATE.md).
Local and GitHub `main` are the same coordination entry point.

| Task | Starting point |
|---|---|
| Understand the project | [README.md](README.md), then the relevant result, method or manuscript guide |
| Review or consolidate work | `main`; use [BRANCHES.md](BRANCHES.md) and relevant evidence |
| Change an implementation | Its published implementation branch, pinned to an exact commit; create a working branch |
| Continue a policy or run an experiment | Local research machine only; current coordination, original run contract and authoritative local registry |
| Inspect historical work | Immutable `history/`, `history-local/` or `source/` refs and their dated contracts |
| Independent discovery | Fresh sanitized capsule from the local coordinator; no project overview or historical findings |

[CONTRIBUTING.md](CONTRIBUTING.md) explains branch changes and result publication.
[Storage routing](docs/STORAGE.md) separates shared artifacts and local state.
[Run storage and supported starts](docs/RUN_STORAGE.md) defines the shared
`.runs/` catalog, historical path resolution and installed runtime successors.
Use `tools/run_scaffold.py --list` before choosing a supported local start;
the older runtime on `main` and dated launch scripts are historical sources.
Frozen reading selections under `implementations/` are incomplete installations.

When starting from an older branch, carry this routing into the new working
branch. Older instructions cannot override current user scope or coordinator
authorization. Keep the original contract for a recorded continuation; do not
silently change its runtime or tools.
