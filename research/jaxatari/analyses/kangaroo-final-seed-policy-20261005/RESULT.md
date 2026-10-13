# Kangaroo final seed0 policy — 5 October 2026

User requested one final seed0 for non-sticky Kangaroo scaffolds, treating removal
of redundant deterministic episodes as evaluator maintenance, not a version bump.

Implemented in all nine canonical scaffolds with sticky0 and identical starts:
A3/A3.1/A3.2, v4.1-ocatari, v4.1.2, v4.1.2-20M, v4.1.3, v4.1.4, v4.2.
Exact branch commits and paths: branches.json. No scaffold version increment.
Export selects [0], launch validation accepts exactly [0] despite development
pool overlap, and integrated A3/A3.1/A3.2/v4.1.4 reservation paths record [0]
without advancing next_seed. Other games retain their distinct held-out panels.
27 synthetic export/contract tests passed plus eight allocator checks. Capsule
sources, runtime, broker, development pools/folds and budgets are unchanged.
Zero gameplay, fresh evaluation, policy alteration or run launches. Existing
runs, results, frozen source snapshots and consumed reservations untouched.
Future starts must pin these updated canonical heads; inherited old game-run
branches are historical implementations and need the same evaluator correction
before reuse. This is a declared deterministic-trajectory exception to freshness,
not evidence of independent held-out validation.

## Coverage limits

Older v2/v3/v3.0.1/v4/v4.1 and A/A2 runtimes default to sticky0.25. They remain
unchanged. This is established from actual make_advance defaults/call sites,
not missing sticky_probability fields interpreted as zero.

v5/v5.1/v5.1.2/v5.2 have sticky0 but random startup NOOPs, so the user's premise
of seed-invariant results does not hold generally. Pending user's clarification,
they retain their panels. Their Runtime.start_noops uses
random.Random(seed ^ 0xA57A_2026).randrange(31): seed0 gives28 NOOP decisions,
seed1 gives1, seed2 gives17, seed3 gives30; each decision advances up to4 native
frames. Therefore0 and1 may start112 versus4 frames later. No new episodes were
run to make this code-level observation. Do not normalize these starts or relabel
old results as seed0. A single v5 seed would select one start instead of sampling
the original start distribution, requiring a documented evaluation protocol change.

Native Kangaroo.reset(key=None) ignores key and calls reset_level(1), as already
verified in the pinned c805a3d evaluator audit. Deterministic actions, fixed runtime
and no additional reset perturbation yield repeated trajectories. Stochastic
policies/process nondeterminism can still vary runs even if native seeds do not.

## Training recommendation and versioning

For the nine identical-start variants, evaluating the same candidate on several
development seeds is redundant. Fold labels do not create separate validation
conditions. A future Kangaroo-specific training protocol should evaluate each
candidate once on seed0, retain frame-horizon coverage, and spend remaining budget
on genuinely different candidate policies or diagnosed states. The final episode
can rerun the frozen policy once to verify packaging/runtime; it must not be
portrayed as a fresh unseen trajectory. Final scores of independent learner runs
still measure learner variability; one environment seed does not replace those
replicates. For random NOOP or sticky variants, keep diverse development starts.

Changing learner-visible pools/folds, evaluation cost/accounting, cached reuse,
promotion criteria or effective policy search budget can change the learned
policy even when duplicate candidate returns were identical. That justifies a
new scaffold/training revision with game-specific scope, unchanged total frame
and time budgets where intended, and an explicit comparison contract. Training
is discussed here, not modified by this maintenance request. Merely removing
redundant final episodes leaves training unchanged and needs no scaffold version
bump under the user's versioning convention. Source commit and evaluator protocol
still identify the maintenance change.
