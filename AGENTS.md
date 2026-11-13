# Repository onboarding

`main` is the canonical coordination and common-core entry. Read
[PROJECT_STATE.md](PROJECT_STATE.md), then only evidence relevant to the task.
Use [CONTRIBUTING.md](CONTRIBUTING.md) for branch and development workflow.
These rules also apply to maintenance.

## Research and engineering judgment

- Prefer clear research questions and a small executable experiment that a
  researcher can trace and change. Add machinery when a research question or
  execution requirement calls for it.
- Simplify the implementation while preserving meaningful experimental choices.
  Make changes to information access, budget, policy identity, evaluation and
  provenance explicit.
- Match claims to evidence, including failures and limits. Keep earlier results
  readable under their original contracts.

## Repository rules

- Inspect branch, working-tree status and registered worktrees before changing
  checkouts. Preserve unrelated work. Develop common-core changes from main.
  Routine run selection needs no new checkout.
- Normal new starts use `tools/run.py`, which selects committed local main and
  automatically exports/reuses an immutable source snapshot. Explicit fixed
  package tags use the same lifecycle. See [RUN_STORAGE.md](docs/RUN_STORAGE.md).
  Historical routes, per-profile admissions and name rewrites are retired.
- The existing shared `.local/jaxatari/run-registry.json` is authoritative;
  `.runs/` owns evidence independently of worktrees. Never reconstruct a missing
  registry as empty. Use the common allocator/lock, preserve failed claims and
  never reuse them. Reconcile new imported experiments before allocating.
  Routine starts consult this register; repository-wide seed scans are unnecessary.
- Execution requires an authorized research task and the designated local
  machine. Commit relevant implementation before starting. Existing active
  processes and old reserved runs are not automatically adopted, restarted or
  resumed. For an explicitly requested historical recovery, preserve its original
  contract/source identity rather than silently porting it.
- Independent discovery uses a fresh context with only the composed sanitized
  capsule and assigned conditions/budget. Never pass historical policies,
  findings, project overview or conversation history as discovery input.
- Run essential, nonredundant checks of changed behavior and interfaces. Each
  test must answer a concrete question whose outcome can change implementation.
  Reuse evidence for unchanged components; repeat only after relevant changes
  or failures. No real game/model/evaluation runs without a separate mandate.
- Record substantive work and limitations, commit on the appropriate branch,
  and update main's PROJECT_STATE and consumed-panel ledger. Run config,
  reservation, status and generated index replace hand-maintained launch plans.
  Registry exports are read-only evidence, not allocation authority.
- All previous runs/analyses are exploratory. Keep historical results and failed
  attempts readable without implying a controlled scientific comparison.
- `history/` and `history-local/` refs and selections under `implementations/`
  and `archive/` retain exact bytes/manifests. Historical implementations remain
  separate unless explicitly integrated. Cross-branch reading is allowed.
- Keep the original Seaquest repository available for Claude Code. Imports are
  snapshots, not automatic synchronization. NUDGE and symbolic-ce-repair remain
  independent. Coordinator evidence is never discovery input.
- Local/GitHub main share their coordination role. New local maintenance work
  is not published without explicit instructions. Never force-push historical
  snapshots or copy local credentials/assets into shared research records.

Current research decisions belong in PROJECT_STATE, not older journals or prompts.
A newer user instruction or declared run contract takes precedence. Carry current
onboarding when working on older branches.
