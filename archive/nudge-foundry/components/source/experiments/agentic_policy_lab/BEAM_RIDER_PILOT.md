# Beam Rider pilot: temporal threat grounding

## Decision

The exact visual incumbent remains the best runnable policy on the common search
panel. The search found a useful lower-variance frontier, but no improvement that
justifies validation. This sketch is therefore **structurally saturated** for now.

Prune two branches:

1. Do not spend more budget on the fixed 4,000-decision return proxy. Its rank
   correlation with complete episodes was `-0.257`, and its winner ranked fifth
   of six after promotion.
2. Do not widen or more densely ground this additive nearest-component velocity
   projection. The best common-panel configuration sets its horizon to zero,
   exactly recovering the source incumbent.

Retain the incumbent's safe rejuvenator behavior. Disabling or delaying it found
interesting variance tradeoffs, but did not improve robust utility.

## Question

The source policy is a strong RGB-only controller but uses single-frame connected
components for danger. Its own memory identifies early deaths before rejuvenators
as the main variance source and recommends temporal threat reasoning. The pilot
asked a narrow causal question:

> Can a minimal velocity belief plus a learned rejuvenator commitment threshold
> reduce early deaths and improve complete-episode robust return?

This deliberately did not repeat the source workspace's unsuccessful danger-radius
sweeps.

## Source and interface discipline

- Read-only source workspace:
  `/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/beam_rider`
- Bound source digest: `ac839ca1f59d`
- Target: unmodified `ALE/BeamRider-v5`, frameskip 4, sticky-action probability
  0.25, up to 27,000 policy decisions
- Policy evidence: current RGB, reward/outcome history, and history constructed
  from those signals only
- Not used: RAM, object annotations, semantic info, seed input, RNG state,
  clone/restore, emulator introspection, or validation seeds

At `prediction_horizon=0`, the adapter is behaviorally identical to the source
incumbent. On seed 300 both scored exactly 616 after 1,000 decisions.

## Sketch

The policy remains ordinary Python. The adapter subclasses the source controller
and adds only a small temporal belief:

1. match current and previous connected components by exact visible color and
   bounded image-plane displacement;
2. estimate one-step `(dx, dy)`;
3. linearly project descending components for a bounded number of policy
   decisions;
4. add projected danger along the swept lane interval without removing the
   incumbent's current-frame danger;
5. optionally delay commitment to the exact-palette rejuvenator until it reaches
   a learned vertical position.

The six typed holes were:

| Hole | Range | Default | Causal role |
| --- | ---: | ---: | --- |
| `prediction_horizon` | 0–6 | 0 | Zero exactly recovers the incumbent |
| `track_distance` | 8–28 px | 16 | Temporal association gate |
| `minimum_descent` | 0–6 px | 1 | Reject stationary/upward tracks |
| `prediction_weight` | 0.25–2.0 | 1.0 | Strength of anticipated danger |
| `rejuvenator_min_y` | 70–135 px | 70 | Delay lateral catch commitment |
| `catch_rejuvenators` | Boolean | true | Enable the conservative catch option |

The fixed incumbent danger radius stayed at 13.

## Protocol

Seed roles were frozen before search:

- diagnostic: 300–301
- search: 310–312
- validation: 400–404, untouched
- historical regression memory: 0–7, not evaluated by this run

Fourteen joint configurations were proposed using Sobol exploration followed by
the mixed-space ExtraTrees surrogate. Every configuration received two common
4,000-decision diagnostic episodes. Promoted candidates received three complete
search episodes. The objective combined mean and lower-quartile return with a
catastrophe floor of 3,000.

The first process used a pre-fix Grounder that did not guarantee promotion of
candidate zero. A corrected cache-resume then evaluated the exact incumbent on
the same complete-search seeds. The registry consequently contains:

- 14 configurations
- 28 diagnostic episodes
- 21 complete episodes across seven configurations, including the incumbent
- 49 episodes total
- zero validation episodes

This resume is important methodological evidence: a tuning pipeline cannot claim
improvement unless the unchanged incumbent is measured on the final common panel.

## Complete-search results

| Policy | Scores on seeds 310/311/312 | Mean | Median | Q25 | Utility |
| --- | --- | ---: | ---: | ---: | ---: |
| Exact incumbent | 4,170 / 7,626 / 8,682 | **6,826** | **7,626** | **5,898** | **6,408** |
| Best searched temporal frontier | 8,568 / 5,506 / 6,112 | 6,729 | 6,112 | 5,809 | 6,315 |
| Conservative temporal safety frontier | 5,956 / 5,086 / 5,218 | 5,420 | 5,218 | 5,152 | 5,299 |

The strongest searched configuration was the final adaptive proposal:

```json
{
  "catch_rejuvenators": false,
  "minimum_descent": 0,
  "prediction_horizon": 3,
  "prediction_weight": 1.0545958896098846,
  "rejuvenator_min_y": 76,
  "track_distance": 27
}
```

It is not a deployable improvement. Relative to the incumbent it had:

- mean return lower by 97.3;
- median return lower by 1,514;
- robust utility lower by 93.6;
- minimum return higher by 1,336;
- sample standard deviation lower (1,621 versus 2,360).

Thus the optimizer discovered a genuine variance frontier rather than a stronger
policy. That is useful evidence that grounding was active, but it does not pass
the end-to-end objective.

## What the temporal branch learned

The projected threat signal was not inert. The searched frontier averaged about
7,024 component-match calls and 4,370 projected-danger additions per complete
episode (calls are instrumentation counts, not unique objects). Nevertheless, it
reached mean sector 6.7 versus the incumbent's 7.0.
The best configuration therefore being `prediction_horizon=0` is substantive
negative evidence, not a failure to exercise the new mechanism.

The likely representational problem is that exact-color nearest-neighbor matching
plus constant-velocity extrapolation does not distinguish threats whose future
lane occupancy matters from harmless craft geometry. Additive projected danger
can cause premature or excessive evasions while preserving all single-frame false
positives. More parameter search cannot supply the missing identity, occlusion,
and time-to-collision semantics.

## Rejuvenator result

The incumbent averaged 4.3 deaths and reached sector 7.0, demonstrating that it
sometimes collected extra ships. The best searched policy disabled catches,
used exactly three ships, and reached sector 6.7. A delayed-catch candidate with
`rejuvenator_min_y=114` used only the initial three ships on all three seeds and
scored a mean of 5,571.

The result does not show that catch timing is already optimal, but it does show
that a single vertical commitment threshold is too weak a policy class. The next
catch revision should be a closed-loop option with an explicit intercept belief,
time remaining, abort condition, and predicted destination risk—not denser search
over `rejuvenator_min_y`.

One instrumentation caveat: `rejuvenator_visible_steps` is only counted when the
catch option is enabled, so zero for catch-disabled policies means "detector not
called," not "no rejuvenator appeared."

## Fidelity transfer

The 4,000-step panel is unsuitable for promotion:

- paired finalists: 6
- utility-rank correlation: `-0.257`
- early winner's complete rank: 5 of 6
- transfer verdict: unreliable

The proxy ends before enough rejuvenator-mediated extra-life behavior and later
sector risk can unfold. It primarily rewards early progress, while the target
depends on a delayed survival loop. Fixed partial return should be replaced by an
event-aligned diagnostic such as performance through the first rejuvenator
opportunity or a fixed number of deaths/sectors. That requires a richer evaluation
stopping contract rather than a larger numeric horizon guessed in advance.

## What to retain and what to prune

Retain:

- typed source-bound sketches;
- common-seed complete evaluation;
- exact SQLite resume;
- mandatory incumbent promotion;
- robust distributional objectives;
- adaptive mixed-space proposals, which found the useful lower-variance frontier;
- explicit fidelity-transfer measurement.

Prune for Beam Rider:

- fixed 4,000-decision return as a racing fidelity;
- further grounding of the present additive linear projection;
- further scalar-only tuning of rejuvenator vertical commitment;
- validation spending for this revision.

Recommended next structural revision:

1. build persistent lane-centric tracks with confidence and occlusion handling;
2. predict lane-entry/time-to-collision rather than projected component radius;
3. express rejuvenator catching as a closed-loop intercept option with abort
   conditions;
4. stop diagnostics at policy-visible events (sector/death/rejuvenator), not an
   arbitrary step count;
5. compare that revision against this exact incumbent on fresh search seeds
   before considering validation.

## Artifacts and reproduction

- Adapter: `experiments/agentic_policy_lab/beam_rider.py`
- Registry: `out/agentic_policy_lab/beam_rider_v1/runs.sqlite3`
- Raw search: `out/agentic_policy_lab/beam_rider_v1/result.json`
- Evidence packet: `out/agentic_policy_lab/beam_rider_v1/evidence.json`
- Human-readable evidence: `out/agentic_policy_lab/beam_rider_v1/EVIDENCE.md`
- Incumbent comparison:
  `out/agentic_policy_lab/beam_rider_v1/incumbent_comparison.json`

Reproduce or resume:

```bash
.venv/bin/python -m experiments.agentic_policy_lab.beam_rider \
  --candidates 14 --workers 2
```

The source workspace was read only and remains unchanged.
