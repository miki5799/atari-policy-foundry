# Venture structural-sketch pilot

## Decision

This run did **not** improve the source Venture policy.  It did expose a useful
pipeline failure mode: parameters for a late option cannot be learned from
ordinary episodic search when stochastic failures usually prevent the option
from activating.  More timing search in this sketch and the fixed 1,200-step
return proxy are pruned.  The fourth-room route families are deferred rather
than accepted or rejected, because the complete-search finalists never reached
their activation condition.

The next Venture revision should first make the three-room prefix reliable or
learn a temporally observed hazard/doorway state.  It should then evaluate a
fourth-room option conditionally on policy-visible entry trajectories, without
claiming those conditional diagnostics as target performance.

## Scope and policy contract

- Source workspace (read-only):
  `/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/venture`
- Source policy/environment digest: `15ab37f332a7`
- Target: `ALE/Venture-v5`, frameskip 4, sticky-action probability 0.25.
- Policy evidence: public RGB frames plus its own prior action/reward history.
- No RAM, object annotations, RNG state, seed input, clone/restore, or semantic
  `info` was exposed to the policy.
- The source workspace was neither modified nor used as an output directory.
- Validation and regression seeds were declared but never evaluated.

The source `VentureFrontierPolicy` already contains three meaningful room
options.  The experiment-local sketch copies that state machine while replacing
only six uncertainties at option boundaries:

1. Wall Room pause before vertical doorway alignment, 6--10 decisions.
2. Wall Room pause after alignment, 6--10 decisions.
3. Third-room inner-wall clearance, x=122--130.
4. Fourth-room route family: hold, direct fire, upper dogleg, lower dogleg, or
   alternating diagonal fire.
5. Fourth-room barrier-phase wait, 0--24 decisions.
6. Fourth-room route-leg duration, 4--16 decisions.

This is a small program sketch, not a vacuous sweep of unrelated scalars.  The
categorical hole changes the macro-action program; the numeric holes ground
known brittle temporal and geometric decisions.

## Evaluation design

Fresh, disjoint seed panels were frozen before the run:

| Role | Seeds | Used |
| --- | --- | --- |
| Diagnostic | 300, 301 | yes |
| Search | 310, 311 | yes |
| Validation | 400--404 | no |
| Regression | 500--504 | no |

One complete source episode took about 11 seconds.  The bounded race therefore
used 14 joint candidates, two 1,200-decision diagnostic episodes per candidate,
a 35% promotion rate, and two complete target episodes for each of five
finalists.  Candidate zero was exactly the source default.  Sobol supplied the
warm-up; only the final two proposals were surrogate-guided.  The selected
candidate was Sobol candidate 8, so the adaptive proposals did not improve the
frontier in this small run.

The robust objective equally weights the mean and lower quartile and subtracts
100 times the fraction of scores below 600.  The exploratory run produced 38
episodes.  Two complete default episodes and two route-ablation episodes were
then added, for 42 total episodes.  Total measured wall time was about 218
seconds.  All complete episodes ended naturally.

## Exact results

The first-pass race selected:

```json
{
  "fourth_leg_steps": 16,
  "fourth_phase_wait": 1,
  "fourth_route": "weave_fire",
  "third_room_clearance_x": 127,
  "wall_post_align_wait": 9,
  "wall_pre_align_wait": 7
}
```

The complete common-seed comparison removes the apparent gain:

| Policy | Seed 310 | Seed 311 | Mean | Lower quartile | Utility |
| --- | ---: | ---: | ---: | ---: | ---: |
| Source default | 600 | 800 | 700 | 650 | 675 |
| Selected candidate | 800 | 600 | 700 | 650 | 675 |
| Candidate timings, route=`hold` | 800 | 600 | 700 | 650 | 675 |

The candidate did not dominate the source policy; it exchanged which seed got
the high score.  The `hold` ablation reproduced the candidate scores, episode
lengths, and event summaries exactly, giving a measured fourth-route utility
delta of zero.

The selected candidate's full episodes reported only two cleanly completed
prefix rooms on both seeds.  Consequently its fourth-room route was never
called.  The 800 on seed 310 came from four positive 200-point events across
five room entries, including re-entry after an unsuccessful room exit, not from
executing the proposed `weave_fire` option after a clean three-room completion.

## Fidelity transfer and brittleness

The 1,200-step diagnostic stage did not rank complete performance:

- five paired finalists;
- utility-rank correlation: `0.0`;
- diagnostic winner's complete rank: `2/5`;
- transfer marked unreliable by the framework.

At 1,200 decisions, seed 300 frequently had only one completed room and seed
301 had two or three.  Thus the proxy mixed four different quantities:

1. early hall survival;
2. successful entry into the Wall Room;
3. the brittle doorway exit timing;
4. whether later holes activated at all.

It did not isolate, or even consistently observe, the fourth-room decision.
The exact return also aliases distinct behaviors: 800 can mean a clean route or
additional rewards after a failed exit and re-entry.

The timing holes do affect trajectories.  Several `(pre, post)` pairs changed
whether seed 301 reached 600 by step 1,200, and the selected `7/9` pair swapped
the complete outcomes relative to the default `8/8`.  They did not improve the
two-seed distribution.  This is evidence of a narrow sticky-action phase
boundary, not evidence for a better robust timing constant.

## Branch decisions

### Pruned

- **Fixed 1,200-step raw return as promotion fidelity.** It has zero measured
  rank transfer and frequently precedes the option of interest.
- **More search over the same six holes.** Complete performance ties the
  default, and the supposed winning structural option was inactive.
- **Treating exact pause counts as the long-term Wall Room representation.**
  Sticky actions turn fixed open-loop counts into seed-dependent phase changes.

### Retained

- Source-bound typed sketches and ordinary Python policy materialization.
- Exact resume and structured event storage.
- Explicit seed-role separation and the prohibition on automatic validation.
- Complete common-seed default evaluation and one-hole causal ablation.  These
  checks prevented a false improvement claim.

### Deferred

- Fourth-room route families.  Their failure to activate is not evidence about
  their quality.  They should be revisited only after a candidate reaches the
  fourth room reliably or in a policy-visible conditional option diagnostic.
- Surrogate search.  It received only two proposals on a misleading objective;
  this run is not an informative test of the surrogate itself.

## Structural diagnosis and next revision

The limiting representation is temporal state, not an insufficiently precise
scalar.  The Wall Room controller observes Winky position but represents moving
barrier phase only as elapsed decision count.  With sticky actions, elapsed
count is not executed displacement and therefore is not a stable sufficient
state.

A higher-value revision is:

1. construct RGB temporal tracks for Winky and the two orange barriers;
2. maintain an action-effect belief from recent observed displacement;
3. replace fixed doorway waits with a closed-loop crossing predicate such as
   barrier phase, clearance, and recent motion confidence;
4. log option activation, completion, and termination explicitly;
5. promote by capability-conditioned metrics (clean room exits and option
   success) while still evaluating promoted policies as complete target
   episodes for performance claims.

This is a structural counterexample: the optimizer was asked to ground a late
option without enough visits or state to identify it.  Expanding the same
parameter budget would optimize activation accidents.  Better temporal belief
and option-level evidence are the simpler and more general repair.

## Reproduction

```bash
MPLCONFIGDIR=/tmp/venture-mpl \
  /Users/mikaelhailu/dev/atari_discovery_suite_new_envs/venture/.venv/bin/python \
  -m experiments.agentic_policy_lab.venture \
  --candidates 14 --workers 2
```

Primary artifacts:

- `experiments/agentic_policy_lab/venture.py`
- `out/agentic_policy_lab/venture_v1/runs.sqlite3`
- `out/agentic_policy_lab/venture_v1/result.json`
- `out/agentic_policy_lab/venture_v1/pipeline_summary.json`
- `out/agentic_policy_lab/venture_v1/EVIDENCE.md`

`EVIDENCE.md` is the framework's automatic first-pass packet.  Its headline
compares the best prefix candidate against the default prefix utility and must
not be read as a complete-episode improvement.  The explicit complete default
and route ablation in `pipeline_summary.json`, and this report, supersede that
interpretation.
