# Repository onboarding

`main` is the canonical coordination and common-core entry. Read
[PROJECT_STATE.md](PROJECT_STATE.md), then only evidence relevant to the task.
Use [CONTRIBUTING.md](CONTRIBUTING.md) for branch and development workflow.
These rules also apply to maintenance.

## What this project is

Atari Policy Foundry studies how tools, information, feedback and budget shape a
coding agent's discovery of an executable game policy, and how that policy performs
under independent evaluation. The framework is part of the research, not
scaffolding around it: explicit conditions, traceable provenance and honest limits
are the methodology. Documentation and records are maintained as the source for
a future thesis or paper, so write methodology as present-tense fact and keep
claims no stronger than the evidence.

## Research and engineering judgment

- Prefer clear research questions and a small executable experiment that a
  researcher can trace and change. Add machinery when a research question or
  execution requirement calls for it, not for completeness or extensibility.
- Simplify the implementation while preserving meaningful experimental choices.
  Dropping a scientific capability is a scope decision to raise with the user,
  not a refactoring result. Make changes to information access, budget, policy
  identity, evaluation and provenance explicit; never change them silently.
- Match claims to evidence, including failures and limits. Earlier results are
  exploratory; read those still in the tree under their original contracts.
- Line counts are supporting evidence only. Judge a change by how easily a new
  contributor can trace and modify a complete experiment.

- Prioritize scientific progress over hypothetical infrastructure robustness.
  Classify review findings explicitly:
  **scientific validity** (a plausible threat to the experiment's conditions,
  measurements or conclusions: fix before relying on affected results);
  **operational blocker** (actually prevents planned work: fix with the smallest
  useful change); or **speculative hardening** (no demonstrated impact: document
  the limitation if relevant, otherwise defer). Do not turn speculative findings
  into required tasks by default.
- Seek reasonable evidence for a scientific claim, not exhaustive proof against
  every possible failure. Prefer a bounded real experiment, targeted checks and
  honest limitations to weeks of redesign. Qualify new behavior as it is used;
  revisit infrastructure when real failures, material validity risks or measured
  bottlenecks justify it.
- Treat one-person maintenance and eventual open-source release as design
  constraints. Resist enterprise-style abstractions, generalized schedulers and
  unrequested future-proofing. In reviews, distinguish **must fix now** from
  **optional later**, state the concrete failure mode and payoff, and recommend
  stopping when the implementation is adequate for the next research question.

## How the documents divide the work

- **AGENTS.md** (this file): persistent rules and judgment. Changes rarely.
- **PROJECT_STATE.md**: working memory. What is in progress, under discussion and
  open, and briefly where the project stands. It is neither a log nor a decision
  record and has no size cap: it grows with open work and is consolidated as work
  closes. Remove an item when it is resolved; its outcome moves to the docs (as
  present-tense fact) or a short result note beside the evidence. Details belong in docs or a named temporary file, not here.
- **docs/**: long-term memory. What the system does and why, written for a reader
  who knows nothing of how it got there. Git history is the log.
- **Reports, analyses and archives** are dated records, not living documents.
  Leave each one unchanged or remove it as a whole; never trim it in place.
  Remove one only after checking that no code, living document or open item
  still needs it and that a published commit contains it; then repoint the
  links. Carry lessons still needed into a new document dated today, keeping
  their failures and limits. Living documents are rewritten in place.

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
  machine, which keeps all reservations, seeds and run records. Only the
  episodes of a reserved evaluation may run elsewhere: on a GitHub-hosted runner
  via `tools/evaluate.py … --remote RUNNER` (see [SETUP.md](docs/SETUP.md)),
  with the reserved commit pushed. Learning stays local. Commit relevant
  implementation before starting. Existing active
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
- A branch and its worktree end with their task. When work finishes, merge it
  or record why it is not merged, then delete the branch and remove the
  worktree in the same step; do not leave either for later. Whenever branches
  or worktrees are touched, also prune those already merged into `main`. Before
  removing a worktree, check that it has no uncommitted or ignored-but-unique
  files and no live process. Delete an unmerged branch only on the user's
  decision.
- Commit substantive work on the appropriate branch and state its limitations.
  Update PROJECT_STATE when the working picture changes. Run config, reservation, status and the
  generated index replace hand-maintained launch plans. Registry exports are
  read-only evidence, not allocation authority.
- Historical implementations remain separate unless explicitly integrated.
  Cross-branch reading is allowed.
- Keep the original Seaquest repository available for Claude Code. Imports are
  snapshots, not automatic synchronization. NUDGE and symbolic-ce-repair remain
  independent. Coordinator evidence is never discovery input.
- Local/GitHub main share their coordination role. New local maintenance work
  is not published without explicit instructions. Never copy local
  credentials/assets into shared research records.

A newer user instruction or declared run contract takes precedence. Carry current
onboarding when working on older branches.
