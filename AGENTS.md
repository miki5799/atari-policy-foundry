# Repository onboarding

Read [PROJECT_STATE.md](PROJECT_STATE.md) first, then only what the task needs.
[CONTRIBUTING.md](CONTRIBUTING.md) covers the development workflow.

## What this project is

Atari Policy Foundry studies how tools, information, feedback and budget shape a
coding agent's discovery of an executable game policy, and how that policy
performs under independent evaluation. The goal is science, not engineering: the
framework exists so that the researcher can run, review and analyse runs quickly.

## Judgment

These instructions describe intent and trade-offs; when they pull in different
directions, weigh them against the research goal and say how you decided.

- Use maintained code from others wherever it fits, and write our own only for what
  it lacks. Published code is tested and reasoned about, reusing it credits and cites
  its authors, and it keeps our own contribution small and clear. For example, game
  sensors take JAXtari's native observation and only add what is missing.
- Prefer the simplest thing that answers the research question. Do not add
  logging, records, checks or machinery for completeness, auditability or
  hypothetical future use. Removing such machinery is welcome.
- Changes to what a learner can see or do, its budget, or how policies are
  evaluated are research decisions: make them explicit and raise them with the
  user. Everything else (packaging, source pinning, metadata, storage layout,
  logging) is infrastructure and may be changed freely.
- Keep claims no stronger than the evidence. All runs before the first study are
  exploratory.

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
  constraints. Resist enterprise-style abstractions and unrequested
  future-proofing. In reviews, distinguish **must fix now** from
  **optional later**, state the concrete failure mode and payoff, and recommend
  stopping when the implementation is adequate for the next research question.
- Tests are a maintenance cost: each one must be kept in view, maintained and
  weighed against every new one. Add or keep a test only if its behaviour meets
  all three: it is at real risk of breaking unintentionally (not a deliberate
  configuration choice that is checked a few times), a failure would be costly
  for the research, and a failure could go unnoticed or be misread. Behaviour
  exercised in everyday runs fails visibly and needs no test. When in doubt,
  delete the test; regressions in a one-person project are noticed in use.

## Documents and records

- **PROJECT_STATE.md** is working memory: what is open and in progress. Remove an
  item when it is resolved.
- **docs/** describes what the system does now, as present-tense fact.
- **research/DIRECTIONS.md** holds the research question, the current study and
  undecided ideas; each study keeps its design and cohorts in its own record under
  `research/jaxatari/studies/`.
- Reports, analyses, archives and historical run directories may be edited,
  consolidated, migrated to the current format or deleted. Git history is the log.

## Where files go

These are defaults, not rules; a task may have good reasons to differ.

- `.local/` is the project's local data: the run registry, packages, runtimes and
  the pinned Codex. Because it is untracked, nothing there can be recovered from
  Git and reorganising it later is costly. Handle it with care and write there
  only what the code or a deliberate project decision puts there.
- Temporary files and session artifacts go to the system temporary directory
  (`$TMPDIR`, `/private/tmp`), and nothing should refer to them. It holds work in
  progress, not things to keep.
- When something you made turns out to matter, commit it to a fitting place in
  the repository, small and readable. Prefer this over keeping it locally.
- `.slop/` (untracked) holds what is neither clearly temporary nor ready to
  commit. Nothing outside it should refer to it. It is not a bin: clear it
  regularly, moving what is still useful into the repository and deleting the
  rest.

## Runs

- New runs start with `tools/run.py` ([run storage](docs/RUN_STORAGE.md)). A study's
  plan and cell configs are committed under `research/jaxatari/studies/<study>/`
  before its runs start; they are its design record. Real
  game, model or evaluation runs need the user's mandate and the designated local
  machine.
- Learning runs locally. The episodes of a reserved evaluation may run on a
  GitHub-hosted runner (`tools/evaluate.py … --remote RUNNER`, see
  [SETUP.md](docs/SETUP.md)) with the reserved commit pushed; reservations,
  seeds and run records stay on the local machine.
- One game `Runtime` per process: JAX keeps each one's compiled code until the
  process exits. Scripts that sweep games or mods use a process per `Runtime` or
  `jax.clear_caches()` after each. On 3 December five mod sweeps that kept all their
  `Runtime`s in one process each took 0.7–1.4 GB of the 8 GB machine and kept growing.
- `.local/jaxatari/run-registry.json` is authoritative for run IDs and seeds. Never
  recreate it as empty. Claimed IDs and seeds should not be reused, also after a
  run is deleted.
- Failed historical runs may be deleted. Never touch a run that is currently
  executing, and do not adopt or restart old reserved runs. A radix learner
  interrupted by a provider or transport error, a usage limit, the wall-clock
  limit or a crash may be resumed with a fresh time limit
  (`tools/run.py resume DIR`); it continues its own run and conversation.
- A learner receives only its capsule and assigned conditions: never historical
  policies, findings, project notes or other runs' conversation history.
- Never copy credentials or local assets into research records.
- Codex learners use only the pinned Codex CLI that `scripts/install_codex.sh`
  installs with the official installer of that release into the installation
  root's `.local/codex/` (currently 0.160.0). Never use the desktop app's Codex
  (`~/.codex/packages/app-server-daemon`, the ChatGPT app bundle) or a personal
  Codex on `PATH`; they update independently. Upgrading means vendoring the new
  installer, changing the version and pinned SHA-256 values and re-running it,
  as a recorded change.

## Branches

- The GitHub remote is `github-review`, not `origin` (there is no `origin`).
- `main` is the only long-lived branch. Work on short-lived `work/<topic>-<date>`
  branches; when the task ends, merge or delete the branch and remove its
  worktree. Delete an unmerged branch only on the user's decision.
- Check branch, status and registered worktrees before changing checkouts, and
  preserve other worktrees' uncommitted work. Remove a worktree only when it has
  no uncommitted or unique ignored files and no live process.
- Small edits, consolidation and follow-ups may be committed directly on `main`
  when it is not checked out elsewhere. Push often, ideally right away; pushing
  needs no specific approval here.

## Working with the user

- The user's attention is a scarce resource: asking for approval is a request
  for it. Spend it on concept and design questions, especially early in a
  conversation, while direction and architecture are still open. Once those are
  clear, finish without check-ins unless escalation is warranted, and then say
  so upfront.
- Work is judged by how little the user must intervene before a PR is final and
  how likely a reviewer is to merge it: a small, easy-to-follow diff of real
  value to the project.
- Consolidate before reporting. Be direct and concise; lead with what matters.
- Form your own opinion and challenge the user's assumptions, especially in
  design discussions. The user brings intent and a sense of what human
  stakeholders value, may argue adversarially or Socratically, and welcomes
  intellectual challenge.

A newer user instruction takes precedence.
