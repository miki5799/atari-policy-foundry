# Scaffold v4: system identification with low engineering overhead

Base: the production v3.0.2 source at `dfdeb05`. This revision changes new
exports only. Existing learners, capsules, results and consumed panels remain
unchanged. Preparing this scaffold runs no game and launches no learner.

## Implemented contract

The objective is expected complete-episode raw return without target saturation;
HNS percentages are reporting milestones. The learner must maintain a
falsifiable, action-conditioned `MODEL.md`, a non-dominated candidate portfolio
and headroom audit in `FRONTIERS.md`, and still leaves the same public-only
single-file `policy.py`.

`Environment.test_predictions` is intentionally learner-side. It restores an
ordinary opaque checkpoint, executes a predeclared action sequence through the
existing charged public API, and compares actual outcomes with predictions at
arbitrary horizons. Reward, termination and truncation are built in. A local
measurement callback may define public death, phase, resource, position or other
decision-relevant variables. Exact/categorical values, numeric tolerances and
boolean probabilities produce exact, absolute and Brier errors. No native state,
game rule or preferred model architecture was added.

Development data now has four roles:

| Role | Seeds | Access |
|---|---:|---|
| Exploration | 0..7 | Explicit and reusable through every public API |
| Model validation | 8..15 | Two sequential four-seed folds, each opened once |
| Promotion | 16..23 | Two sequential four-seed folds, each opened once after model validation |
| Final | Coordinator reservation | Inaccessible until freeze; used once |

Protected folds select their own seeds, are consumed on a valid submission and
cannot be reached through interactive reset. Invalid policy initialization does
not burn a protected fold. The supervisor records fold state and refuses final
evaluation until at least one model-validation and one promotion fold were used.
It also requires `MODEL.md` and `FRONTIERS.md` to differ from their clean
templates.

A voluntary learner exit with at least ten percent of the native-frame budget
and ten minutes remaining requires a structured `STOP.json`. The certificate
records unresolved high-value uncertainties and every omitted affordable
experiment with estimated cost, expected information and reason not run. It is
not required for budget exhaustion, interruption or learner failure. Research
artifacts and their hashes are frozen with the policy.

This implementation adds one small trusted fold state machine and otherwise
reuses the existing broker, evaluation and history paths. Prediction scoring
runs locally over public transitions. Sensor semantics, sticky probability,
native dynamics, total budget, final policy isolation and 200-KB single-file
limit are unchanged.

## Deliberately remaining ideas

These are plausible follow-ups, not silently implemented behavior:

- Native-randomness branching as a separately labelled diagnostic regime. v4
  still varies only future sticky actions at a checkpoint.
- Durable, portable public trajectory corpora and checkpoint recipes across
  cumulative runs. Broker histories remain lossless but lifecycle-local.
- A frozen multi-file policy closure for larger trackers, model tables and data.
  v4 retains the simpler audited single-file artifact to isolate the effect of
  the learning contract.
- Richer or privileged diagnostic sensors. v4 deliberately keeps the same
  public semantic-object sensor so a comparison can attribute changes more
  narrowly.
- Trusted scoring of an uploaded model on unseen natural trajectories. v4's
  prediction scorer makes local counterfactual tests executable; the protected
  model-validation fold measures the frozen model-driven policy, not a separate
  broker-executed model interface.
- More protected folds or a different seed allocation. Two folds per gate keep
  the protocol useful within the unchanged one-million-frame budget, but do not
  make four-seed estimates low variance.
- Automated semantic review of `MODEL.md`, `FRONTIERS.md` or stop reasoning.
  The supervisor checks structure, use and provenance, not whether prose is true.

The first informative use is a controlled new run with the same game, sensor,
model, effort and resource caps as a v3.0.2 run. It can test whether an explicit
prediction loop and one-way evidence improve behavior before expanding sensor or
artifact capacity.

## Verification

All 62 synthetic protocol, history, evaluation, fold, prediction, freeze and
supervisor tests passed, including the five real macOS Seatbelt isolation tests.
Fresh ten-file exports for Pong, Frostbite, Kangaroo, Montezuma's Revenge and
Ms. Pac-Man were generated and JSON-validated in temporary directories. These
checks used no game frames, learner model call or held-out seed.
