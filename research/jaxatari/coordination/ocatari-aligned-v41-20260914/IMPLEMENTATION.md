# JAXAtari v4.1 — development contract

This is the JAXAtari scaffold on branch `jaxatari-scaffold-v4.1-ocatari`.
The branch name describes the adoption history, not the environment backend.
Development revisions are Git commits, not separate .1/.2 scaffold versions.
No learner has started on this development scaffold. Freeze version, source,
evaluator, data and runtime identity when reserving an actual learning run.
Historical branch records and verification snapshots retain their original names.

- One background evaluation engine serves Python and CLI; CLI waits in the client.
  Both use 64-decision reservation chunks, with failures retaining reservations.
  CLI releases completed job records; immutable episode histories remain readable.
- Probes compose Environment.restore/actions in the public client. The broker only
  handles status, evaluation jobs and public environment operations.
- Environment owns transport, sessions, checkpoints, public histories and submission.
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

Current verification is in verification.json. Previous snapshots keep their own
source scope; this refactor does not claim measured gameplay or token-use gains.

Verification: 66/66 tests pass with no skips, including real isolated policy workers;
five fresh CLI-sandboxed capsules import the public APIs and deny all four selected
private/source paths under both Python commands. Compared with 8fb4f0b: production
Python falls 2,993→2,760 lines; tests/fixtures 1,593→1,392 lines; 84→66 tests.
TOOLS remains 261 lines (previously 270). Counts include comments/blank lines;
moving prediction code alone is not counted as a size reduction.
