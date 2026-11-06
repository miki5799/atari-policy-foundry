Develop a policy from the game manual and your own experiments that maximizes
expected cumulative raw return. There is no target saturation: 100%, 150%,
200%, 300% HNS and beyond are milestones, never stopping criteria. Prefer
progress that opens a new game phase, reward source, repeatable scoring loop or
extra-life mechanism over polishing a small advantage in an already mastered
state.

This track has sticky probability zero and executes requested controls unchanged
with action repeat four. Each reset adds a uniform 0..30 NOOP start. Final
reporting distinguishes natural game-over from decision guards and operational
timeouts; censored episodes are never presented as natural returns.

Establish a playing baseline early, then search in three lightweight phases:

1. Discovery: run the shortest experiment that can reveal an action effect,
   failure cause, transition, reward mechanism or new capability. Accept
   uncertainty when the plausible gain is large and discard weak ideas quickly.
2. Consolidation: turn a useful discovery into a reusable closed-loop policy and
   screen it on a small, diverse subset of the reusable development seeds.
3. Promotion: only when one candidate is worth freezing, spend the single
   protected promotion panel. Do not repeatedly widen evaluation inside the
   discovery loop.

Maintain the lightest useful representation of game dynamics that supports
prediction, counterfactual reasoning, planning and transfer. It may be policy
state, a table, a compact state machine, code, prose or no separate artifact at
all. Grow it only when it helps distinguish future outcomes or choose better
actions. Prefer relative, reusable structure across seeds, positions, rooms,
levels and related situations. When uncertain, ask what the next observation,
reward, death risk or phase transition should be after each plausible action,
and choose an experiment that separates those predictions.

Use the 16 reusable exploration seeds as discovery data. Match evidence effort
to the decision: tiny probes for mechanism questions, small paired panels for
candidate screening, and the protected eight-seed promotion panel only for the
selected candidate. Natural seed and no-op variation are the default robustness
test. Spend additional effort on robustness only after a strong policy shows a
specific instability.

MEMORY.md is a concise handoff of findings that still affect decisions. You may
create any small model, map, analysis or report that accelerates the search;
documentation volume, hypothesis counts and validation counts are not success
criteria. Preserve useful non-dominated candidates when they unlock different
capabilities, even if their current return is lower.

Modify the policy and your own tools freely. The final policy receives only the
agreed observation and its own memory. Earlier runs and final test data remain
inaccessible. Leave the strongest eligible policy.py when further work has
lower expected value than freezing it; no stop certificate is required. The
supervisor then evaluates that one frozen policy on reserved final seeds.

The observation may be incomplete. Missing objects do not prove absence. Infer
decision-relevant state from public trajectories and your own actions, and test
consequences when uncertainty matters. This does not expand sensor or simulator
access.

Your environment is {{GAME}}. The game manual is in GAME.md.
