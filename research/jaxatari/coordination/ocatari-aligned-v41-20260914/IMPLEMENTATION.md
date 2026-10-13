# JAXAtari v4.1 — development contract

This is the JAXAtari scaffold on branch `jaxatari-scaffold-v4.1-ocatari`.
The branch name describes the adoption history, not the environment backend.
Development revisions are Git commits, not separate .1/.2 scaffold versions.
No learner has started on this development scaffold. A run records Git commits, dirty status and its config. Policy source is captured
and sandboxed; exhaustive dependency manifests and repeated installation audits
are omitted during development. Git/config alone do not reproduce dependency drift.
Historical branch records and verification snapshots retain their original names.

- One background evaluation engine serves Python and CLI; CLI waits in the client.
  Both use 64-decision reservation chunks, with failures retaining reservations.
  Completed jobs are saved in the existing public-history SQLite store; results
  remain retrievable without manual release. Only active jobs occupy scheduler state.
- Probes compose Environment.restore/actions in the public client. The broker only
  handles status, evaluation jobs and public environment operations.
- Environment owns one RPC response/error handler, sessions, checkpoints, public
  histories and submission. Public limits use max_steps; results use steps/return;
  both comparison tools use baseline and name. History selection uses history=cp.history.
  Prediction scoring is `instruments.test_predictions(env, ...)`, alongside the
  other public instruments; no duplicate method or compatibility wrapper remains.
- Exploration seeds 0..7 are reusable. Four disjoint four-seed validation folds
  cover 8..23 in sequence. Each is consumed once, after valid isolated preflight.
  There are no model-validation/promotion stages or mandatory-consumption gate.
  Fold consumption is recorded, not interpreted as model or final-policy validity.
- STOP.json is an optional reason note, preserved without schema validation.
  Supervisor records learner exit/deadline and remaining budget. Missing/malformed
  prose cannot prevent final evaluation of an otherwise eligible saved policy.
- The complete starting documentation remains requested. Only obsolete migration
  prose and instructions invalidated by this cleanup change. Larger context reduction
  is a future ablation in IDEENKATALOG.md, not this implementation.

Exact restore deliberately abstracts simulation through world models. Public state
search, contracts/handoffs, paired action/policy experiments, event windows and bounded
reports remain. Predicates/models/controllers come from the learner; no privileged
diagnosis. Instance memory copying does not snapshot module globals; changed policies
need compatible memory and full-episode validation. Missing horizons remain unknown.

Controls, sensors, game manuals, 7200s/1M native-frame budget and 20 reserved final
seeds remain. Source-complete modular Python policies support make_policy()/Policy();
200 KB/128-file bounds and the existing OS sandbox remain. No-restore transfer,
automatic case ranking/regression and new game integrations are not part of this work.

One shared EXPERIMENT.json supplies defaults; the root selector only chooses a game.
Per-game duplicate configs, the cumulative-continuation branch and three obsolete
check scripts are removed. Fresh-run reservation, seed separation, budget accounting,
source capture and actual OS isolation remain. Existing detailed initial context
remains requested; major shortening stays a later ablation.

Current verification: verification.json. The suite keeps rare/high-impact failure
coverage rather than nominal API cases. Background-job measurements use synthetic
CPU policies and identical histories; they do not establish Atari throughput or
policy-quality improvements. See CONSOLIDATION.md for decisions and measurements.
