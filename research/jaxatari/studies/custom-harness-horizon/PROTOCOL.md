# Policy-test horizon choice

Status: proposed study protocol, 15 November 2026. No runs are authorized or
allocated by this document. The custom backend must first complete its separately
bounded qualification. Study settings are frozen before confirmatory execution;
unresolved settings below are not launcher defaults or implicit authorizations.

## Question and intervention

Does allowing a coding learner to choose policy-test horizons improve the quality
of its final executable policy under the same available environment-frame and
wall-time budgets, compared with a fixed test horizon?

Both arms use `tools: "policy-tests"`, synchronous tests, trajectory feedback,
free policy-development instructions, and no supplied journal instruction. One
arm uses `tests.frames: "chosen"`; the other uses a positive fixed frame count
aligned to action repeat four. The learner chooses policy revisions, test timing,
and permitted Train subsets in both arms. This is a horizon-choice intervention,
not a prescribed experiment-order intervention or an ablation of all autonomous
experimentation. Self-created notes and analysis scripts remain allowed.

The current framework already expresses this contrast. A custom backend gives
request/context/termination control but is not necessary to express the two arms.
A Codex-versus-custom qualification comparison remains a separate system
comparison, not an estimate of the horizon-choice effect.

## Fixed conditions and measured consequences

Use the same committed backend implementation, model route and requested model,
reasoning settings, initial instructions, context policy, shell-tool semantics,
output limits, learner request limits, policy format, game dynamics, startup,
public observations, Train-panel construction, and final evaluation contract.
The generated horizon instructions and public `TEST_FRAMES` value are part of the
intervention and are retained in each capsule manifest. Backend choice and
feedback level are not varied in the same comparison.

The available frame budget is primary. The same wall-time and model-request
ceilings apply as additional constraints. Record actual model usage, wall time,
charged/observed/completed frames and test lengths/counts for every learner.
Equal ceilings do not imply equal actual expenditure; show which limits bind.
Differences in observations, test counts and policy revisions can be consequences
of horizon choice and must not be matched away after the run.

## Development and confirmation

Choose development game(s), a fixed-horizon candidate and a bounded development
allowance before qualification or tuning begins. Select the fixed horizon using
only development evidence. Do not choose it from confirmatory outcomes. Record
any development-based choice and freeze both resolved recipes before confirmation.

The study execution contract must supply these still-open values:

- Development and confirmatory games/variants and their rationale.
- Fixed horizon, learning frame/time limits and custom learner limits.
- Model/access identity, interpreter/package identity and source commit/package.
- Number of independent discoveries per arm, practical effect of interest, and
  precision/power rationale informed by development variance and compute limits.
- Allocation blocks and randomized execution order, maximum attempts and policy
  for external infrastructure failures. No discretionary replacements of weak
  runs or automatic resumes.
- Evaluation metric/horizon, number of fresh held-out episodes per frozen policy,
  and the declared aggregate across games if multiple games are used.
- Total model, learning, evaluation, wall-time and storage allowance, including
  failure contingencies, and designated execution machine.

Do not upgrade the shared interpreter/packages between a learner and its
independent evaluation. The current evaluator requires its parent's exact runtime.
No policy, discovery notes, held-out result, or coordinator history enters another
independent learner context.

## Allocation and independent evaluation

The common registry and allocator remain authoritative. Failed claims stay
consumed. Use fresh independent discoveries as the replication unit. Final
episodes are nested measurements of each policy, not extra learner replications.

Default to independently allocated learning/evaluation starts and block by game
and execution period. A common-random-number pairing is optional only if an
explicit allocation contract authorizes panel sharing without changing registry
semantics. Never copy seed identifiers between runs to manufacture pairing.
Freeze the selected policy before separate evaluation and keep held-out feedback
unavailable to learners and ongoing development.

## Analysis and interpretation

Report the valid-artifact frequency and every assigned learner's terminal status.
Report held-out returns for evaluable artifacts with learner-level uncertainty,
retaining episode results and censoring/failure information. A missing return is
missing, not zero. Conditional performance among valid artifacts has a selection
limitation; report it beside the artifact-production rate. A composite success
measure needs a separately predeclared threshold and cannot be invented afterward.

For multiple games, predeclare the aggregation/normalization and keep game-level
results visible. Analyze uncertainty at the discovery level (and game level where
appropriate), not by treating all evaluation episodes as independent learners.
A small pilot or a nonsignificant effect does not establish equivalence.

Secondary observations are actual test-length allocation, repeated testing,
policy revisions, valid tool-call rates, model expenditure, and game-specific
progress where an existing reliable measure is available. Request traces support
observable process claims, not claims about hidden reasoning or attention.
More tests or higher development return alone do not establish better discovery.

The useful outcomes include a practically meaningful advantage, a well-bounded
small effect, a cost/quality trade-off, and an explicitly inconclusive estimate.
This study does not establish general tool superiority, simulator equivalence to
ALE, or robustness to changed game dynamics. Transfer evaluation is a separate
scope with its own budget if the eventual claim needs it.

## Handoff

Before execution, materialize the two recipes from the qualified custom example,
resolve every open setting above, verify that only the intended condition changes,
and commit the study inputs and analysis specification. Obtain a separate mandate
for the exact bounded run set. Store results and a short dated result note beside
this protocol; keep durable framework behavior in the framework guide and open
coordination work in PROJECT_STATE.
