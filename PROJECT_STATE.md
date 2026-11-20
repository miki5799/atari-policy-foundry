# Project state

Working memory: what is in progress, under discussion and open, and where the
project stands. Maintenance rules are in [AGENTS.md](AGENTS.md). Settled behavior
is documented under [docs/](docs/); evidence stays at its own paths.

## Where the project stands

The framework in this tree runs one experiment contract per run. A grouped
configuration resolves to explicit conditions; the same contract drives the learner
capsule, the broker's permissions and the run record. Five tool offers (policy
tests, free interaction, classic experiments, instruments and repair, hypotheses)
are combined with separate choices for instructions, feedback, journal and backend.
Synchronous and asynchronous policy tests share one job path; learners choose the
length of each test unless a run fixes it. Learning starts are fixed Train and
Validation panels or freshly drawn from the shared seed registry. Both backends,
Codex and OpenCode, use the same accounting and see the same status. External
search runs on the same execution and scoring. Defaults: 7,200 seconds and 1M
native learning frames; a default run needs about 3.8 GiB of free disk.

A run ends with the freeze. Evaluation is a separate step with its own
configuration (`tools/evaluate.py`). Compression and upload are maintenance
(`tools/maintain_runs.py --pending`); each run records its maintenance stage and
errors, and a maintenance failure never fails a run.

Entry points: [framework guide](docs/framework/README.md) (German),
[working together](CONTRIBUTING.md), [run storage](docs/RUN_STORAGE.md) and the
[verification record with historical crosswalk](research/jaxatari/coordination/framework-redesign-20261112/README.md).
New starts use `tools/run.py` on an immutable snapshot of committed local main.
Historical runs are being migrated to the current run format
(`tools/migrate_runs.py`, branch `work/run-migration-20261116`).

The Seaquest/free/Codex pilot completes learning, freeze and independent
fresh-seed evaluation. See the [14 November qualification record](research/jaxatari/coordination/redesign-live-qualification-20261114/README.md)
for source identities, checks and limits. The later private audit-label fix
(`a8c73450`) is accepted on synthetic evidence: it adds two bounded labels to a
private telemetry event and changes no contract field, accounting or learner
view. The synthetic suite (`tests/consolidation`) passed on `main`
after the 15 November merges. Not live-qualified: the learner-facing text
changed on 15 November (`RUN.md` and `TOOLS.md` of every capsule, the removed
`probe` operation, the journal request for `structured`), the audit labels
themselves (so "every
dispatched operation was permitted" is not yet shown on a real run), OpenCode,
checkpoint offers, fresh starts, protected Validation with scalar feedback,
external search and maintenance (compression and upload). The first real run
that uses each of these qualifies it.

## In progress

- **Radix context compaction** (issue #20, branch `work/radix-compaction-20261120`).
  Radix stops at 90 % of the context window with `context_window_limit`; a
  DonkeyKong free run ended this way on 19 November. Port Codex 0.160's
  auto-compaction so the run continues. Remove this item and the README caveat
  when merged.
- **First study.** The [interactive access contract](research/jaxatari/studies/interactive-access-20261116/README.md)
  fixes S1 at four learners per arm and game in Seaquest and Ms. Pac-Man.
  The queue places a separate S2 feedback comparison with new controls after
  S1. First runs qualify their arms. The shared run store records attempts,
  evaluations and operational holds.
- **Old installation kept for pinned packages.** Since the locked setup
  ([setup](docs/SETUP.md), issue #14), new starts use `.venv` from
  `uv sync --locked`. Packages built before it (`s1-s2-20261116`,
  `preset-core-20261114`) still need `.local/jaxatari/venv` and
  `.local/jaxatari/upstream` and are started with
  `--python .local/jaxatari/venv/bin/python`; the S1/S2 scheduler does so for
  all its learners and evaluations. Remove the old installation only after
  those evaluations. Not yet exercised against the new environment: the
  Seatbelt policy worker, the learner sandbox and its forbidden-path probe;
  the first real run on new main qualifies them. The branch removed the
  evaluation transfer option (`evaluation.upstream_commit`); a policy is now
  evaluable only on the simulator commit it learned with. Restoring transfer
  for modified-game studies is a pending scope decision.
- **Simulator migration** to JAXtari v0.2.0 ([issue #15](https://github.com/miki5799/atari-policy-foundry/issues/15)),
  after #14. It changes Seaquest and Ms. Pac-Man dynamics, so it is a change of
  experimental condition.
- **Controlled learner backend** ([issue #10](https://github.com/miki5799/atari-policy-foundry/issues/10),
  [radix harness](docs/framework/07-radix-learner.md)). The default
  `codex-0.160` profile behaves like Codex 0.160 for `gpt-6.1-sol` (code mode
  through the pinned `codex-code-mode-host`, `apply_patch` through the pinned
  Codex, Codex's request format, retries and limits); `codex-0.160-direct`
  offers the direct tools. The
  [radix S1/S2 block-one study](research/jaxatari/studies/custom-s1-s2-20261118/README.md)
  runs the eight block-one cells with it; each frozen policy is evaluated on a
  GitHub Linux runner right after its learner. Not yet exercised live: HTTPS
  fallback, 401 recovery and reconnecting after a dropped connection.
  Open for that study: `s1-b1-mspacman-tests` has no eligible attempt (a01
  and the manual retry a02 both stopped on account failures), and the queue
  will not retry it. The queue resumed on 19 November with package r3
  (`c2b31776`). Linux-vs-macOS scoring parity with the Codex reference
  evaluations is unchecked. See the study README.
  Running from 19 November: S1 free-tools learners for Frostbite, Donkey Kong
  and King Kong, Codex reference and radix, two learners in parallel
  ([s1-free-games-20261119](research/jaxatari/studies/s1-free-games-20261119/README.md)).

The redesign is adopted on `main` (merge `1a3f035f`, PR #8). Rollback is
`git revert -m 1 1a3f035f`, or `--package preset-core-20261114` per run (with
the old interpreter, see above).

## Open

- **Known limits carried into the first study.** Results report a mean with
  per-episode returns but no dispersion and no replicate concept; a single
  run's mean is not a condition's score. Feedback is a real axis only for
  `policy-tests`; the five offers are three access levels (tests; sessions;
  sessions with checkpoints) plus shipped materials. A study on a pinned
  package (S1/S2) evaluates with that package's exact interpreter and
  packages, so its old installation must stay unchanged until its evaluations
  end; on current main an evaluation needs the parent's simulator commit and
  an environment matching `uv.lock`. The CLI stderr of
  the pilot shows an auxiliary-model metadata warning and one sandbox denial
  whose causes are not established. Upload is enabled in the installation
  (`.local/jaxatari/hf-archive.json`), so the first
  `tools/maintain_runs.py --pending` call compresses and uploads real evidence,
  beginning with the pilot's, with code that has run only synthetically.
- **Learner design.** Test length, evaluation, the offer ladder, the journal
  levels and the capsule text are settled and in the framework guide. Of the
  [learner-docs plan](research/jaxatari/coordination/learner-docs-plan-20261115/README.md),
  A2, A3 and D3 are not recorded as decided; each recommends no change.
- **Documents against code.** A mismatch record of 15 November (in Git history
  before 17 November) listed statements in living documents that did not match
  the code at `23f02191`. Not re-checked since; guide chapters 01, 03 and 06
  changed after it.
- **Residue.** The `single-file` freeze path in `policy_bundle.py` (the worker
  accepts only `python-bundle`; the file ships into every autonomous capsule,
  so removing the path changes learner-visible bytes and needs a decision),
  two always-true telemetry checks outside the broker
  (`capabilities/evaluations.py`, `controllers/search_evaluator.py`), and the
  names `profile` (in `tools/run.py`) and `foundation` (for the Codex learner
  context; no rename decided).
- **Historical runs.** Migrated on 17 November: `tools/migrate_runs.py apply`
  gave the 127 historical runs with a frozen policy and a current config the
  current run format (current contract in `recipe.json`, `config.current.json`,
  `ATTENTION.md` in 61 of them, originals in `legacy/`). `tools/evaluate.py`
  accepts all 127; `migrate_runs.py undo` restores any of them exactly. The
  [triage](research/jaxatari/coordination/framework-redesign-20261112/TRIAGE.md)
  of all 251 crosswalk rows keeps 130 (83 port, 47 port with attention) and
  would drop 121; the six zero-score King Kong blind/scalar runs are kept,
  because their zero score is a result of the condition. Recorded evaluation
  episodes replay exactly under the current runtime
  ([evidence](research/jaxatari/coordination/framework-redesign-20261112/REPRODUCTION.md)).
  Open: which runs to delete (nothing is deleted yet); the JAXtari v0.2.0
  migration (#15), which changes Seaquest and Ms. Pac-Man dynamics, so their
  historical policies must be evaluated on `c805a3d` before it; later, moving
  the remaining S1/S2 runs to the new installation as a last edit, and a name
  and location for the crosswalk that match its purpose.
- **Compute.** Learning is local only. Evaluation episodes can run locally or on
  a GitHub-hosted macOS or Linux runner ([SETUP.md](docs/SETUP.md#remote-evaluation-github-actions)),
  with immutable evaluation panels separated from repeatable execution attempts
  (`#21`), automatic reattachment to interrupted remote jobs (`#12`), evaluation-only
  game modifications (`mods`, `#11`), and a dynamic `flock`-protected queue
  (`.runs/_control/evaluation-queue.json`, `tools/evaluate.py enqueue|pull|queue`,
  `#22`) shared across remote runners, idle local time windows (`--local-window`)
  and a provider-neutral bundle adapter for Google Colab (`colab`). All 15
  remaining Frostbite / Ms. Pac-Man mod-transfer evaluations completed through
  this queue on `ubuntu-24.04` with 0 failures and 199/199 bit-for-bit
  cross-platform episode parity, completing all 54/54 groups of the 27 October
  panels and all 18/18 groups of the 16 November follow-up panels
  ([record](research/jaxatari/evaluations/mod-transfer-remote-20261117/README.md)).
  The [batched evaluator](research/jaxatari/analyses/batched-evaluator-20261027/REPORT.md)
  analysis remains an unimplemented proposal.
- **Backlog notes (15 November).**
  - External evaluation compute: GitHub Actions evaluation and interrupted-job
    recovery are on `main` (see SETUP.md); the Colab CLI adapter is wired to the
    same remote job bundle and awaits live account qualification; sharding of
    single panels larger than one 6 h runner job remains open.
  - Sticky actions: learners have used 0.25 or none and the framework does not
    learn with sticky actions for now. Ms. Pac-Man learner runs showed unintuitive
    results under sticky actions; not yet investigated.
  - Case studies from earlier runs are used on the assumption that a rerun in this
    framework would give similar results; a rerun is to do.
  - Study design beyond the roadmap: the roadmap sets aside autonomous learning
    against external search (twelve differing contract fields) and transfer
    until S1 has policies, and reports return only because behavioural
    measures are not built. Reference policies are not planned anywhere.
  - Tracked as GitHub issues only: telemetry size per run
    ([#9](https://github.com/miki5799/atari-policy-foundry/issues/9)) and a
    replay-video exporter for new runs
    ([#7](https://github.com/miki5799/atari-policy-foundry/issues/7)).
- **Out of scope for now.** A direct LLM transport, further agent backends, new
  search strategies and Pi. Sticky actions during the start prelude are lower
  priority than the rest of the consolidation.

## Research direction

The framework exists to compare conditions under which an agent discovers a
policy: freely interacting versus testing whole policies, how much feedback it
receives, journaling and context, learning from fixed versus freshly drawn starts,
autonomous learning versus externally controlled search, and transfer of frozen
policies to modified games. All existing runs are exploratory and establish no
controlled comparison. Which studies come next, and at what run counts, is not
decided; local compute bounds the number of runs. Studies live outside the
framework and reference its run contracts.

## Where to look

- [Lessons from the exploratory runs](docs/EXPLORATORY_LESSONS.md).
- [Results](results/README.md) (exploratory, dated), [JAXAtari studies](research/jaxatari/studies/)
  and [analyses](research/jaxatari/analyses/). Consult only for their question and
  recorded scope.
- [Branch map](BRANCHES.md).
- The earlier chronological overview is in Git at
  `7592634e6c79566ac249a192a1e16cd647f3c932:PROJECT_STATE.md`. Its routes and
  launch snapshots are historical.
