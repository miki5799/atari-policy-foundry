# Seaquest tracking and action-effect counterexamples

## Scope and evidence

This is an exploratory counterexample-guided revision of the generic temporal
tracking and sticky-action components at parent `b773e45`.  The external
Seaquest repositories were read-only.  Policy inputs remained public OCAtari
objects plus requested actions; private detector slots and cloned sticky RNG
state were used only by `seaquest_diagnostics.py` to score beliefs.  The
diagnostic never restores a clone.

Historical complete traces showed that the supplied temporal policy could be
worse than a snapshot policy (held-out IQM 214 versus 481 in the `_high`
experiment).  A fresh seed-10 replay exposed the more specific limiting case:
at decisions 1 and 9, 75% of requested movement frames executed while the
player remained blocked at the surface.  The parent posterior reported only
2.3% and 3.7% executed fraction and merged the explanation into 97.5% and
95.8% `blocked_or_autonomous` probability.

## Hypotheses and falsification criteria

1. **Execution/effect factorization.** Sticky execution, visible requested
   effect, blocking, and autonomous motion are joint rather than mutually
   exclusive explanations.  Predicted effect: lower execution-fraction MAE and
   Brier score, especially when an executed action is blocked.  Falsify if the
   five-seed private-truth calibration does not improve or if full policy
   behavior regresses.
2. **Uncertainty-aware association.** Identity confidence must include both
   row and column competition plus motion continuity.  Predicted effect: larger
   confidence separation between stable motion and projectile-slot
   discontinuities without increasing real stable-slot switches or velocity
   error.  Falsify on any regression in persistent-slot continuity or velocity.
3. **State-conditional action effects.** A global action mean cannot represent
   an action that moves freely in the interior and is blocked at a boundary.
   Predicted effect: lower online primary-track prediction RMSE, including the
   executed-and-blocked subset.  Falsify if replay prediction error rises.

## Implemented mechanism

- `StickyActionEstimator` now maintains a posterior over carry-over motion,
  factorizes prefix execution from controlled/blocked/autonomous motion source,
  treats effect-equivalent FIRE variants correctly, and propagates the sticky
  prior through missing primary observations.
- `ActionBelief` exposes requested/previous **execution** separately from
  requested/previous visible **effect**, blocking, and autonomous probability;
  old serialized beliefs remain readable.
- `MultiObjectTracker` uses symmetric assignment margins and motion-continuity
  evidence.  Ambiguous matches contract position uncertainty and raise track
  confidence more slowly.
- `LocalWorldModel` learns a global free-motion effect and a generic 24-pixel
  location-conditioned executed effect.  Thus boundary blocking is retained as
  real local dynamics rather than contaminating the global action effect.

No Seaquest category, coordinate, controller rule, RAM address, or sticky
realization enters these generic modules.

## Commands and seeds

Focused regression:

```bash
MPLCONFIGDIR=/private/tmp/nudge-mpl \
/Users/mikaelhailu/dev/NUDGE/.venv/bin/python -m pytest -q \
  experiments/agentic_learning/tests
```

Private-truth replay, search seeds 10--14, 500 decisions:

```bash
MPLCONFIGDIR=/private/tmp/nudge-mpl \
/Users/mikaelhailu/dev/NUDGE/.venv/bin/python \
  -m experiments.agentic_learning.seaquest_diagnostics \
  --seaquest-root /Users/mikaelhailu/dev/seaquest_counterexample_distillation_high \
  --policy /Users/mikaelhailu/dev/seaquest_counterexample_distillation_high/artifacts/diagnostic_repair2.py \
  --seeds 10,11,12,13,14 --max-steps 500 \
  --output experiments/agentic_learning/seaquest_diagnostics_seed10_14.json
```

Full natural episodes used the same command with `--max-steps 5000` and output
`seaquest_end_to_end_seed10_14.json`.  Parent results were reproduced from an
unmodified `git archive b773e45` with the same diagnostic adapter and are in
the corresponding `_before.json` files.

## Results

### Short counterexample panel (2,500 decisions)

| Metric | `b773e45` | Revised | Change |
|---|---:|---:|---:|
| Execution-fraction MAE | 0.3070 | 0.0129 | -95.8% |
| Direction-change fraction MAE | 0.2529 | 0.1193 | -52.8% |
| Execution Brier | 0.2101 | 0.0021 | -99.0% |
| Primary one-step RMSE | 1.6614 | 1.1499 | -30.8% |
| Executed-and-blocked RMSE | 1.1841 | 0.6608 | -44.2% |
| Stable private-slot switches / continuities | 0 / 8,038 | 0 / 8,038 | preserved |
| Stable-slot velocity RMSE | identical per seed | identical per seed | preserved |

Projectile detector slots are reused and therefore are not exact physical
identity truth.  As a diagnostic of replacement/occlusion ambiguity, 793
large acceleration discontinuities were mined.  Mean identity confidence fell
from 0.6404 to 0.5937 there, versus 0.9041 to 0.8805 on stable projectile
motion; the stable/discontinuous confidence gap grew from 0.2637 to 0.2868.
The tracker correctly remains uncertain rather than pretending the reused slot
proves identity.

### Complete behavior regression (search seeds 10--14)

All ten parent/revised runs terminated naturally.  Both versions produced the
same per-seed returns `1590, 1730, 140, 1880, 1650`, median 1,650, and four
deliveries.  This is an important neutral end-to-end result: the evaluated
historical snapshot policy does not consume action belief or world-model
predictions, so representation improvements must not be presented as a return
gain.  Across these complete trajectories, however, execution MAE improved
from 0.3378 to 0.0113, execution Brier from 0.2584 to 0.0019, primary prediction
RMSE from 1.7229 to 1.0364, and blocked prediction RMSE from 1.4121 to 0.7326.

## Rejected variants and remaining limits

- Robust acceleration clipping was rejected: stable-slot velocity RMSE rose
  from roughly 0.18 to 0.32 and assignments changed without reliably removing
  projectile spikes.
- Merely dropping blocked samples from the global motion model was rejected:
  primary RMSE rose from 1.66 to 1.74 and blocked RMSE from 1.18 to 1.73.  This
  counterexample motivated the retained location-conditioned model.
- Seaquest's RAM detector slots are strong continuity truth for persistent
  hazards but not for rapidly reused missile slots.  Exact projectile identity
  remains unobservable from the deployment contract.
- No clone-free controller in this experiment consumes `LocalWorldModel`, so
  the measured downstream gain is prediction/calibration plus exact behavioral
  preservation, not a new Seaquest score.  A subsequent CEGIS iteration should
  compare a planner or policy that actually consumes the revised belief against
  the same five search seeds before expanding evaluation.
