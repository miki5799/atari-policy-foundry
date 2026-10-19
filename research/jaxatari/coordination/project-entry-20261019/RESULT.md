# Project entry on main — 19 October 2026

The main repository directory now checks out `main` at the local installation.
README, AGENT_START and AGENTS provide the current coordination route and common
`tools/run_scaffold.py` starter. BRANCHES and the tools guide point to this route.
The README labels its retained result preview with its original snapshot date.
Implementations and historical foundries remain separate; no runtime was merged.

## Preserved work

- `maintenance/jaxatari-system-assets-20260928` remains at
  `a5a6f7626a9ca3bffe4f6409cf4e89dc3b34c5cd`.
- `.local/jaxatari/worktrees/coordination-main-v42` remains registered, detached at
  `dbe5f475c3451f6650fff33d4bc7957241e2965c`. Its unrelated PROJECT_STATE edit and
  `research/jaxatari/analyses/a2-all-runs-20261001/` remain uncommitted and byte-identical.
- All 210 preexisting untracked root entries retain their contents or symlink
  targets at their original paths. Of these, 47 paper-score files are identical
  to files tracked on `main`. Their original files, modes and modification times
  are preserved under `.local/jaxatari/project-entry-20261019/root-collisions/`;
  the original locations now contain the identical tracked files.
- Local before-state hashes, the foreign diff and verification records remain
  in `.local/jaxatari/project-entry-20261019/`. No worktree was removed or reset.

## Targeted verification

The primary checkout, retained detached coordination worktree and exact installed
Standard source worktree resolve the same installation, `.runs/` root and
supported routing. An existing historical run prefix resolves to the same
migrated owner from all three. Each of the six families passed read-only
`--help`; no run directory was created. [Machine-readable details](RESULT.json)
record exact source pins and CLI-output hashes. These checks apply to that
snapshot, not later runtime successors, and make no experiment/resume claim.

Registry, availability, catalog and relocation hashes are unchanged. All prior
ledger values are preserved; only a project-entry pointer was added. No run,
reservation, model request, evaluation, game frame, replay, data migration,
compression or process stop occurred. Scientific STOPs remain in force.
All changes are local; nothing was pushed. Foreign changes were preserved,
not incorporated into `main`.
