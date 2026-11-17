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
Historical runs keep their original contracts and results; none was migrated or
restarted.

The Seaquest/free/Codex pilot completes learning, freeze and independent
fresh-seed evaluation. See the [14 November qualification record](research/jaxatari/coordination/redesign-live-qualification-20261114/README.md)
for source identities, checks and limits. The later private audit-label fix
(`a8c73450`) is accepted on synthetic evidence: it adds two bounded labels to a
private telemetry event and changes no contract field, accounting or learner
view. The full synthetic suite (`tests/consolidation`, 23/23) passes at
`2ef0a050`. Not live-qualified: the audit labels themselves (so "every
dispatched operation was permitted" is not yet shown on a real run), OpenCode,
checkpoint offers, fresh starts, protected Validation with scalar feedback,
external search and maintenance (compression and upload). The first real run
that uses each of these qualifies it.

## In progress

- [Custom learner](docs/framework/07-custom-learner.md), Issue #10. The
  [synthetic qualification](research/jaxatari/coordination/custom-harness-qualification-20261115/README.md)
  covers the shared lifecycle, isolated account setup and immutable package.
  The [access probe](research/jaxatari/coordination/custom-harness-qualification-20261115/ACCESS_PROBE_RESULT_2026-11-15.md)
  passes after the account owner confirms the included allowance and disabled
  credit fallback. The
  [Seaquest pilot](research/jaxatari/coordination/custom-harness-qualification-20261115/SEAQUEST_PILOT_RESULT_2026-11-15.md)
  executes live interaction and settles 622 frames, then reaches the 64 KiB
  SSE limit before submission. The [follow-up qualification](research/jaxatari/coordination/custom-harness-qualification-20261116/RESULT_2026-11-16.md)
  completes real Train tests, policy freezes and fresh-start evaluation in all
  three scoped Seaquest conditions. Long-context operation remains open.
  The first
  [horizon study](research/jaxatari/studies/custom-harness-horizon/PROTOCOL.md)
  [feasibility block](research/jaxatari/studies/custom-harness-horizon/pilot-20261116/README.md)
  uses the existing fixed/chosen test-horizon contract. The default
  `codex-0.160` profile now gives the model Codex 0.160's code mode, run by the
  pinned `codex-code-mode-host` (checked offline against the pinned Codex
  executable); the earlier direct tools remain as `codex-0.160-direct`. A
  bounded live probe of code mode on the SIWC route is open.

- **Codex S1 and S2 first blocks.** S1 block one produced four frozen
  policies. Three evaluations have complete panels. The Seaquest policy-tests
  panel contains 19 of 20 valid episodes and has no primary score.
  The [S2 block-one launch](research/jaxatari/studies/s2-first-block-launch-20261117.py)
  uses the original study snapshot and progress record. It runs the four
  trajectory and scalar conditions in Seaquest and Ms. Pac-Man, then evaluates
  their eligible frozen policies. Later blocks are on hold.

## Open

- **Known limits carried into the first study.** Results report a mean with
  per-episode returns but no dispersion and no replicate concept; a single
  run's mean is not a condition's score. Feedback is a real axis only for
  `policy-tests`; the five offers are three access levels (tests; sessions;
  sessions with checkpoints) plus shipped materials. Evaluation requires the
  parent run's exact interpreter and packages, so no installation upgrade may
  fall between a study's learning runs and its evaluations. The CLI stderr of
  the pilot shows an auxiliary-model metadata warning and one sandbox denial
  whose causes are not established.
- **Documentation language.** The framework guide is German, most other documents
  are English. Not yet decided; translation is deferred.
- **Learner design.** Test length and evaluation are settled. Remaining questions
  on instructions and tools are unsettled; decisions go into the framework guide.
- **Residue.** The unused `single-file` policy format in the policy worker,
  placeholder learner fields in the search contract, always-true telemetry checks
  in the broker, and the names `profile` (in `tools/run.py`) and `foundation`
  (for the Codex learner context).
- **Historical runs.** The crosswalk maps retained runs to new configurations and
  marks divergences. Running or migrating historical conditions through this
  framework has not started.
- **Frostbite / Ms. Pac-Man mod transfer**
  (`.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01`,
  [contract](research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/README.md)).
  Stopped: the 44 reserved seeds and up to 864M evaluation frames would take days
  locally. Eight of nine cells finished; Ms. Pac-Man `random_ghost_navigation` did
  not. It will not be continued. `queue-status.json` still reads "running" but no
  process exists. A short result note beside the data is still to be written; after
  that, remove this item.
- **Compute.** Execution is local only. The
  [batched evaluator](research/jaxatari/analyses/batched-evaluator-20261027/REPORT.md)
  and [external compute](research/jaxatari/analyses/external-compute-20261028/REPORT.md)
  analyses are unimplemented proposals.
- **Out of scope for now.** Further agent backends, new search strategies and Pi.
  Sticky actions during the start prelude are lower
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
- [Branch map](BRANCHES.md), [source selections](implementations/README.md).
- The earlier chronological overview is in Git at
  `7592634e6c79566ac249a192a1e16cd647f3c932:PROJECT_STATE.md`. Its routes and
  launch snapshots are historical.
