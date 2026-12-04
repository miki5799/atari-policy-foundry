# Research directions

What the framework is for, the study under way, and ideas that are not decided.
Nothing here is commissioned except the six-condition study; an idea becomes a study
only when someone fixes its comparison, controls, replicate count and analysis.
All results so far are exploratory and establish no controlled comparison.
This is coordinator knowledge, never input for learners.

## Question

How do tools, information, feedback and budget shape a coding agent's discovery of
an executable game policy, and how does that policy perform under independent
evaluation? The framework's axes (field names in parentheses, see
[recipes](../docs/framework/02-rezepte.md)) are: free interaction versus testing whole
policies (`tools`), how much feedback the learner receives (`feedback`), journaling
and context (`journal`, `learner.context_view`, `learner.compaction`), fixed versus
freshly drawn starts (`starts`), autonomous learning versus externally controlled
search (`search`), and transfer of frozen policies to modified games (evaluation
`mods`). Studies live outside the framework and reference its run contracts. Local
compute bounds the number of runs.

## Current study: six conditions

[Study record](jaxatari/studies/six-condition-20261128/README.md), issues
[#64](https://github.com/miki5799/atari-policy-foundry/issues/64) (design, frozen
treatment rules, predeclared contrasts) and
[#60](https://github.com/miki5799/atari-policy-foundry/issues/60) (analysis and
follow-ups). Two baselines (L0 model prior, L1 host-run iterative synthesis) and a
2×2 factorial of shell × interactive game (A–D). The follow-ups that #60 keeps
open, none a gate for the main study:

- **What learners do with their capabilities.** Classify shell programs and game
  interactions (aggregate, fit, search parameters, test hypotheses, branch from
  checkpoints) with a rubric fixed before comparing arms; evidence-linked case
  studies (anomaly → experiment → code change → verified consequence), including
  failures.
- **Learning efficiency.** Frames, wall time, tokens, tests and revisions per arm;
  optionally a predeclared set of intermediate candidates evaluated independently.
- **Checkpoints on their own.** C and D both have checkpoints, so D−C says nothing
  about checkpoints; a checkpoint-off D is a separate later contrast.
- **Unfamiliar dynamics and prediction.** Train under one game modification the
  manual does not describe, or ask learners to predict held-out interventions;
  needs an explicit training-mod condition, which the runtime does not offer yet.

## Planned: native stochasticity during learning versus mod transfer

Hypothesis: native stochasticity during policy development improves generalization
to unseen game modifications, motivated by sharp mod-transfer drops in
deterministic Kangaroo and smaller drops in stochastic Frostbite, Seaquest and
Ms. Pac-Man ([records](jaxatari/evaluations/mod-transfer-remote-20261117/README.md)).
Planned comparison: games with native stochasticity and mods, learned once on a
broad panel and once on a fixed seed (configurations open). First step: evaluate the
`seedbreadth-access-v1` policies across mods (Frostbite and Ms. Pac-Man have panels;
Seaquest is open except `fixed0-rollout`). Mods for this are chosen with
[configs/games/MODS.md](../configs/games/MODS.md).

## Ideas, none decided

- **Objective.** Return to the natural end versus return within a fixed horizon
  (`objective`). Changing only the wording and changing the operational goal are
  two different investigations.
- **Asynchronous testing.** Free interaction tests asynchronously by default;
  `tests.mode: sync` is the ablation. More throughput in the same time can itself be
  the effect; look at frame and time budgets separately.
- **Test horizon.** Learner-chosen (`tests.frames: "chosen"`, the default) versus
  fixed. Revision depth, reaching later game phases, and final quality at the same
  total budget; keep test horizon, learning budget and evaluation horizon apart.
- **Fixed or fresh starts.** Reusable Train starts versus freshly drawn episodes;
  related: one fixed start versus several at the same budget. Start variation must
  be checked per game: several games vary only by the NOOP count (see below).
- **Feedback.** `blind`, `scalar` or `trajectory` with otherwise identical access.
  Feedback is a real axis only for `policy-tests`.
- **Information presentation.** Summaries, paging, order and highlighted events
  over the same accessible information; presentation, extra information and
  analysis by helpers are separate axes.
- **Policy scaffold.** A named perception–memory–decision structure as orientation;
  naming and prescribed processing steps are different conditions. The policy
  contract stays unchanged.
- **External search versus autonomous learning.** Their contracts differ in twelve
  fields, so this is a comparison of bundles, set aside until the autonomous arms
  have policies.
- **Behavioural measures.** Results report return only (cleared mazes, rooms
  reached, rescues and avoidable collisions are not built); no reference policies
  are planned.
- **Sticky actions during learning.** Learners have used 0.25 or none; Ms. Pac-Man
  runs under sticky actions gave unintuitive results that were not investigated.

## Constraints every study design must respect

- **Start variation.** Without sticky actions, Breakout, Donkey Kong, Enduro,
  Kangaroo, Montezuma's Revenge, Phoenix and Skiing depend only on the NOOP count
  (0–30); Donkey Kong has 16 distinct starts after FIRE
  ([analysis](jaxatari/analyses/start-order-20261126/README.md)). A 20-start fresh
  panel then holds about 14 distinct episodes and can repeat Train starts, and with
  `startup: none` every start is the same episode.
- **Replication.** Twenty evaluation episodes measure one frozen policy. The unit
  of a condition comparison is the independent learner.
- **Simulator identity.** Policies learned on different simulator revisions of a
  game are different conditions, even under one simulator name.
