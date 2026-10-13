# Frostbite temporal tracking and sticky-action experiment

## Outcome

This exploratory iteration improves the generic temporal representation without
adding a Frostbite category or policy branch. Private detector slots, RAM, and
realized sticky actions are used only inside the diagnostic scorer; policy and
belief construction receive public object observations and requested actions.
Sticky actions remain enabled throughout.

On the real vertical/door trajectory for diagnostic seed 0, the original
conflated action-effect estimate had executed-fraction MAE `0.4026` and Brier
score `0.2628` against realized sticky frames. The factored execution/effect
belief has MAE `0.0981` and Brier `0.00026`. Its supported-state MAE is
`0.0913`, down from `0.9846`. On seeds `0,1,2` (`36` action changes), the new
MAE is `0.1158` and Brier is `0.00035`; supported and unsupported MAE are
`0.1301` and `0.1117` respectively.

The 180-step NOOP trace reaches a real `x=0 -> 159` platform wrap. Without a
periodic axis it creates and expires two avoidable tracks and has velocity MAE
`0.1831`. With `cyclic_x_period=160`, both churn counts are zero and velocity
MAE is `0.0873`. On the same trace, replacing the old category-wide autonomous
motion mean with signed fast/slow phase reduces one-step world-model MAE from
`0.5011` to `0.0754` over `2,497` predictions.

The historical clone-free vertical/door policy still returns exactly `1150` on
each of seeds `0,1,2` and terminates after `695` decisions. This is an
end-to-end no-regression result, not a reward improvement: that policy uses
positions, door visibility, and one vertical phase bit, not velocity or the
action posterior. A larger held-out return panel was therefore not justified
for this exploratory component change.

## Hypotheses and falsification criteria

1. Periodic topology, rather than a larger Euclidean gate, should preserve an
   object's identity and signed velocity at wrap. Falsify if wrap create/expire
   pairs or velocity error do not fall on the identical trace.
2. Player displacement contains support transport and cannot directly identify
   sticky execution. Subtracting relational support motion and factoring
   execution from physical blocking should calibrate realized-prefix estimates.
   Falsify if fraction MAE or Brier does not fall, especially in supported
   states.
3. A category-wide autonomous displacement average aliases opposing objects and
   quantized phase. Signed fast/slow regimes should improve next-step motion.
   Falsify if regime-conditioned MAE does not beat the category mean.

All three predicted changes occurred. The full policy return stayed constant,
as predicted for a controller that does not consume the repaired fields.

## Implementation

- `MultiObjectTracker` supports an optional cyclic X period, topology-correct
  observed displacement and support overlap, weak public appearance evidence,
  and assignment-ambiguity-aware identity confidence.
- `BeliefStateBuilder` requires primary track continuity, identifies an unlabeled
  supporting object geometrically, and exposes observed, transport, and residual
  motion.
- `StickyActionEstimator` maintains a posterior over protocol sticky prefixes
  separately from physical blocking/autonomous motion. Missing observations
  retain the protocol execution prior rather than asserting zero execution.
- `LocalWorldModel` excludes extrapolated tracks, uses topology-correct observed
  displacement, and conditions motion on signed fast/slow phase while preserving
  phase through zero-displacement rollout steps.
- `frostbite_temporal_diagnostic.py` reproduces wrap, calibration, motion-model,
  churn, identity-switch, and full-trajectory measurements. It imports the
  external environment read-only and labels its capability boundary explicitly.

## Commands and provenance

Parent commit: `b773e459b018655c4644c42b44a0d03cc31b035a`.

```bash
FROSTBITE_ROOT=/Users/mikaelhailu/dev/frostbite_counterexample_distillation
PYTHON=/Users/mikaelhailu/dev/NUDGE/.venv/bin/python

MPLCONFIGDIR=/private/tmp/frostbite-temporal-mpl "$PYTHON" \
  -m experiments.agentic_learning.frostbite_temporal_diagnostic \
  --frostbite-root "$FROSTBITE_ROOT" --seeds 0 --policy noop \
  --max-steps 180

MPLCONFIGDIR=/private/tmp/frostbite-temporal-mpl "$PYTHON" \
  -m experiments.agentic_learning.frostbite_temporal_diagnostic \
  --frostbite-root "$FROSTBITE_ROOT" --seeds 0 --policy noop \
  --x-period 160 --max-steps 180

MPLCONFIGDIR=/private/tmp/frostbite-temporal-mpl "$PYTHON" \
  -m experiments.agentic_learning.frostbite_temporal_diagnostic \
  --frostbite-root "$FROSTBITE_ROOT" --seeds 0,1,2 \
  --x-period 160 --max-steps 900

"$PYTHON" -m pytest -q experiments/agentic_learning/tests
python -m compileall -q experiments/agentic_learning
```

The focused suite reports `23 passed`. Source compilation succeeds. The
optional Seaquest live smoke cannot run in this checkout because the pre-existing
`experiments.seaquest_counterexample_distillation` package is absent; no claim is
based on that smoke.

## Remaining counterexamples and limits

- Per seed, `28/32` apparent slot switches occur as bulk platform
  discontinuities at life/scene resets; four are isolated. Stable detector slot
  identity is not necessarily physical identity across a reset, so these are
  reported rather than optimized against blindly. A reusable scene-boundary
  identity model remains open.
- Collision-risk aggregation is still poorly calibrated and can dominate a
  planner even when motion prediction improves. This iteration does not claim
  improved hazard planning.
- The factored posterior calibrates requested execution. Physical action-effect
  truth is intrinsically partially identified when motion is blocked or the
  player is absent; `blocked_probability` and low confidence expose that limit.
- The next decision-relevant test is a policy or planner that actually consumes
  phase-conditioned support trajectories. It should first be evaluated at a
  handful of cloned landing/hazard checkpoints, then run clone-free on full
  episodes only if those branches beat the position-only incumbent.
