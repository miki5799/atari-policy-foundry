# Cross-environment policy-learning pilots

## Scope and decision status

Five exploratory pipelines tested the same small learning substrate against
substantially different visual Atari controllers: River Raid, Bank Heist,
Venture, Beam Rider, and Pitfall. Each policy remained ordinary Python. The
framework supplied typed holes, common-seed evaluation, robust objectives,
adaptive proposals, resumable evidence, and an explicit transition from
parameter grounding to structural revision.

These runs are search evidence, not independent validation. All declared
validation panels remained untouched. External discovery workspaces were loaded
read-only and no candidate was installed into a source controller.

## Headline results

| Environment | Complete common-panel outcome | Decision |
| --- | --- | --- |
| River Raid | Utility 2,032.25 -> 2,142.67 (+5.4%); mean +0.75%, lower variance | Retain as exploratory robustness frontier |
| Bank Heist | Utility 210.83 -> 250.83 (+19.0%); mean 226.7 -> 276.7 | Retain pursuit-aware branch; revise topology and pursuit state |
| Venture | Default and selected candidate both utility 675; proposed route option was inactive | No improvement; defer option until it can be reached and observed |
| Beam Rider | Incumbent utility 6,408 vs best searched 6,315 | Keep incumbent; temporal projection sketch is saturated |
| Pitfall | Utility 3,158.1 -> 6,702.5; mean scene 25.5 -> 33.5 | Retain two-position option-boundary revision as exploratory frontier |

The scores are not comparable across games. Their value is the diversity of
outcomes: the framework found useful interacting parameters, refused two false
improvement stories, exposed inactive mechanisms, and identified recurring
representation limits.

## The strongest cross-environment result: arbitrary prefixes failed

Every fixed step-prefix proxy failed to preserve the ordering of candidates:

| Environment | Prefix length | Rank correlation with complete utility | Prefix winner's complete rank |
| --- | ---: | ---: | ---: |
| River Raid | 350 | -0.051 | 5 / 5 |
| Venture | 1,200 | 0.000 | not discriminative |
| Bank Heist | 1,500 | -0.029 | 4 / 6 |
| Beam Rider | 4,000 | -0.257 | 5 / 6 |
| Pitfall | 3,500 | -0.143 | 3 / 6 |

This is not merely noisy evidence. In several games the prefix systematically
omitted the delayed causal effect being optimized: late River Raid collisions,
Bank Heist chain resets, Venture room reachability, Beam Rider rejuvenators and
later sectors, and Pitfall's recurring option regimes. More prefix seeds cannot
repair a stopping rule that excludes the relevant behavior.

Consequently, arbitrary partial-return racing is disabled as a default design
principle. A cheaper fidelity is now a hypothesis that must demonstrate transfer
on a small paired panel before it may prune candidates. Otherwise, search uses
complete target episodes. The preferred replacement is an event-aligned or
capability-conditioned diagnostic, such as the first rejuvenator opportunity,
a completed room transition, a bank-chain milestone, or a particular recurring
route regime. Such a diagnostic must still earn trust empirically.

## What the implementation demonstrated

### Typed sketches are useful without becoming a policy language

The strongest result came from leaving semantic controller code intact and
exposing only uncertain causal quantities or small structural choices. Pitfall
found a coupled two-pixel change in two option rendezvous positions. Either
change alone was non-robust; together they nearly doubled the search utility and
advanced the route by eight scenes on average. This interaction is exactly the
kind of continuous grounding problem that manual one-constant-at-a-time edits
miss.

Bank Heist found a pursuit-aware, clearance-first policy branch rather than only
a threshold adjustment. River Raid's mixed search found a lower-tail and
variance tradeoff. Conversely, Beam Rider correctly selected the zero temporal
horizon, recovering the source incumbent, and Venture revealed that its proposed
route mechanism rarely activated. Typed holes therefore supported both useful
discovery and useful falsification.

### The final panel must always contain the unchanged incumbent

An early Grounder implementation allowed candidate zero to be eliminated before
the final common panel. That makes an improvement claim impossible: a selected
candidate can only be compared fairly with the unchanged policy under the same
seeds, horizon, and target dynamics. The Grounder now always promotes the
baseline, and the evidence layer compares against the baseline's latest common
stage. Beam Rider and Bank Heist were repaired by explicitly completing the
baseline panel; Pitfall used the corrected behavior natively.

### Adaptive search is useful only when its evidence is valid

The first ExtraTrees proposal found River Raid's best complete candidate, and a
later proposal found Beam Rider's genuine lower-variance frontier. This supports
retaining adaptive mixed-space search. Pitfall supplies the counterexample: the
surrogate learned from a non-predictive prefix and proposed two configurations
with a catastrophic complete seed. The proposer did its job; its objective did
not represent the target. Surrogates should therefore adapt from complete or
transfer-qualified evidence, never acquire authority merely because a proxy is
cheap.

### Raw return often aliases the capability of interest

Venture can score through re-entry without demonstrating clean deeper-room
progress. Bank Heist return does not by itself expose chain resets or pursuit
failure. Pitfall needed maximum scene, timed crossings, vine releases, and
treasures to show that the gain represented route capability rather than only a
different penalty trajectory. Environment adapters should report a small number
of policy-visible capability events alongside reward. They are diagnostic and
Pareto signals, not replacements for target return.

## Where the policies remain limited

The recurring bottleneck is no longer numeric grounding. It is temporal state
and closed-loop action abstraction:

- Bank Heist needs corridor/junction identity, police headings, remembered mine
  state, and options that terminate on observed junction outcomes.
- Venture needs reliable activation evidence, temporal tracks for Winky and
  barriers, and crossing predicates that close the loop rather than replay a
  timed macro.
- Beam Rider needs lane-centric identity, occlusion confidence, time to lane
  entry, and a rejuvenator intercept option with an abort condition.
- Pitfall needs a new closed-loop option for the recurring regime around scenes
  33--34 rather than more tuning of already successful rendezvous constants.
- River Raid needs late-corridor threat evidence rather than broader tuning of
  its six current holes.

Sticky actions amplify all of these defects. A fixed action duration is not a
reliable physical motion; it is an uncertain intervention. Policies need a
belief over recent action effects and must terminate maneuvers from observed
state, not elapsed commands alone.

## Retain, revise, and prune

Retain:

- semantic Python policies with a small typed sketch;
- Sobol coverage and mixed-space adaptive proposals;
- complete common-seed panels and mandatory incumbent inclusion;
- robust distributional reporting plus raw episode scores;
- SQLite provenance, exact resume, seed roles, and compact evidence packets;
- explicit capability events and counterexample-driven structural escalation.

Revise next:

1. Add reusable temporal object tracks with identity confidence and occlusion.
2. Add a sticky-action/action-effect belief owned by the policy.
3. Add a compact closed-loop option protocol: initiation, belief/state update,
   action, success, failure, timeout, and abort.
4. Allow event-aligned diagnostic stopping and record option activation and
   outcome explicitly.
5. Ground holes on complete evidence until a proposed cheaper fidelity passes a
   paired transfer audit.

Prune:

- arbitrary step-prefix partial-return racing as the default;
- larger sweeps inside a sketch after recurring failures show missing state or
  missing option structure;
- claims based on a selected final candidate without the exact incumbent on the
  same panel;
- parameters for mechanisms whose activation and causal opportunity were not
  observed;
- surrogate optimization trained on a fidelity already shown not to transfer.

## Recommended next experiment

The next shared implementation should be the smallest temporal-option slice,
not another environment-specific parameter sweep. Bank Heist is the most useful
first integration because its failures simultaneously exercise visual topology,
pursuit belief, persistent memory, and closed-loop navigation. Beam Rider should
then test the same interfaces under dense threats and occlusion. A successful
slice should improve an explicit behavioral capability before broad score
optimization: complete a junction circuit without reversal in Bank Heist, or
execute and abort a rejuvenator intercept from observed state in Beam Rider.

Only after that mechanism works end to end should the project add richer local
dynamics models or neural residuals. The portfolio does not reject those ideas;
it identifies the temporal state and option boundary they need in order to have
a well-posed target.

## Detailed records

- `RIVER_RAID_PILOT.md`
- `BANK_HEIST_PILOT.md`
- `VENTURE_PILOT.md`
- `BEAM_RIDER_PILOT.md`
- `PITFALL_PILOT.md`

Machine-readable results and resumable registries are under
`out/agentic_policy_lab/<environment>_v1/`.
