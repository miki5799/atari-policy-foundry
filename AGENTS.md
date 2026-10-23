# Repository onboarding

This repository's `main` is the canonical coordination entry point. Start a
normal session by reading [PROJECT_STATE.md](PROJECT_STATE.md), then only the
branch records and evidence relevant to the user's task. [AGENT_START.md](AGENT_START.md)
explains how to choose a run contract. These instructions also apply when the
user asks for repository maintenance rather than a game experiment.

The primary installation checkout stays on `main` for normal project entry.
The common starter dispatches to exact installed source versions. Run starts
and scaffold selection require no new development checkout. The adopted common research core
lives on `main`; historical foundries remain separate.

- Inspect the current branch, working-tree status and registered worktrees
  before changing checkouts. Preserve unrelated work.
- Coordinators may inspect branches, source histories, archives and results.
  There is no repository-wide ban on cross-branch reads. Preserve the two
  foundry implementations on separate branches until explicitly integrating them.
- `main` contains the adopted common core, coordination, overview documents,
  research records and frozen source selections. For an explicitly requested recovery, preserve the recorded run contract and
  source identity. Do not port or merge a policy merely to start it.
- Keep the original Seaquest repository available for Claude Code sessions.
  Imports are snapshots, not automatic synchronization.
- Run only essential, non-redundant tests of changed behavior and interfaces
  where a failure in later use would incur substantial cost, invalidate results
  or be difficult to reverse. Each check must answer a concrete open question
  whose outcome could change the implementation. Reuse existing verification
  evidence for unchanged components; a duplicated scaffold needs only minimal
  checks of the intended differences and their direct effects. Do not run full
  suites or add verification loops for general reassurance. Repeat checks only
  when relevant changes or new failures invalidate the previous evidence.
  Stop verification once the necessary checks pass.
- Before evaluating, consult the canonical consumed-panel ledger on `main` AND
  newer reservations/results on relevant branches and in retained source repos.
  Branch-local empty state does not prove freshness. Reserve before execution,
  freeze code, data, evaluator and runtime identity, and preserve failures.
- Supported local starts use `tools/run_scaffold.py` and the exact installed
  successor pins in [docs/RUN_STORAGE.md](docs/RUN_STORAGE.md). Run evidence
  lives in the shared installation's `.runs/`, independently of the worktree.
  Historical entry points and arbitrary output directories are retired for
  production. Do not resume an old run merely because its status says learning.
  The shared Git installation's
  `.local/jaxatari/run-registry.json` is authoritative for new reservations in
  the exclusive seed namespace >=100000000; `flock` protects allocation.
  Legacy records remain in main's ledger, with path-only registry entries.
  Routine starts consult this register, not repository-wide historical scans.
  Reconcile only new external/imported experiments before using this path.
  Never reconstruct a missing registry as empty or reuse failed reservations.
  Per-run config/manifest/status and the shared registry replace hand-maintained
  launch plans and per-run branch/config copies; main keeps the routing pointer.
- Independent discovery agents must start in fresh contexts with only exported
  sanitized capsules and their assigned budgets. This coordination context is
  not an independent discovery run. Never pass historical policies, findings,
  this overview or conversation history into those agents.
- After substantive work, commit results on the appropriate branch and update
  main's PROJECT_STATE.md and consumption ledger with pointers and limitations.
  Keep historical verification snapshots labeled with their original scope.

Current research priorities and result status live in PROJECT_STATE.md, not in
this instruction file. Older branch-local journals and prompts are historical
context; they do not override the user's current scope or a newly declared run
contract. Carry this onboarding routing explicitly when starting work on an
older branch that predates these files.

Local and GitHub `main` have the same role. Historical Foundry branches are published;
new maintenance successors remain local until explicitly published.
`history/` and the formerly local-only `history-local/` refs are immutable
historical snapshots. See CONTRIBUTING.md and BRANCHES.md before opening a
new implementation branch. Run execution is restricted to the designated local
research machine; a clone elsewhere is for coordination, review and development.
Portable result exports cannot replace the runner's authoritative registry.
Never initialize an absent local registry as an empty one.

Source selections under implementations/ and archive/ retain exact bytes and
manifests. Develop common-core changes from main; qualify the exact source before
changing a production route. For historical runtimes edit their
corresponding implementation branch.
NUDGE and symbolic-ce-repair remain independent. Historical imports and
provisional source snapshots are coordinator evidence, never discovery input.
