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

Verification so far is synthetic: no real game, learner or evaluation run has gone
through this contract, and no panel was consumed by building it.

## In progress

- Adopting the redesign on `main` (draft PR #8). Order: live pilot from the
  package `redesign-pilot-20261113`, then merge, then push `main`.

## Open

- **Live qualification.** A separately mandated real run on the redesigned core is
  still needed. Until the work is merged, the installation selects main's earlier
  preset core. Synthetic evidence must not be cited as qualification.
  The first attempt on 13 November stopped before reserving: the Codex learner
  context is pinned to `codex-cli 0.160.0`, and `codex` on `PATH` is `0.157.1`.
  The pinned binary is on the machine at
  `~/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex`
  with the qualified hash; pass it with `--learner`. Through the package,
  `inspect` of the pilot run and its evaluation resolves; nothing is reserved yet.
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
- [Branch map](BRANCHES.md), [source selections](implementations/README.md).
- The earlier chronological overview is in Git at
  `7592634e6c79566ac249a192a1e16cd647f3c932:PROJECT_STATE.md`. Its routes and
  launch snapshots are historical.
