# Deterministic Kangaroo successor — 20 October 2026

Native Kangaroo reset ignores its key. With sticky actions disabled and no
random startup NOOPs, changing seed numbers cannot create a held-out gameplay
situation. Deterministic policies reproduce the same trajectory.

New versioned profiles preserve their parents and public game/sensor/context:

- `a32-kangaroo-deterministic-v1` (`kangaroo`)
- `study-experiment-free-kangaroo-deterministic-v1` (`kangaroo-free`)
- `study-experiment-rollout-kangaroo-deterministic-v1` (`kangaroo-rollout`)

All use reusable development start `[0]`, no protected/generalization folds,
no required fold consumption, and exactly one final episode with the inherited
800K-native-frame ceiling. One fresh registry seed remains an accounting ID;
it does not establish gameplay novelty or generalization. The study successors
are a new contract, not members of the original six-run cohort. Stochastic
policy behavior, if chosen, does not turn native seed IDs into environment
variation; a single episode does not estimate its distribution.

The shared starter redirects only new `inspect`/`reserve`/`start` commands for
the old Kangaroo study IDs to the named successors. Existing `execute`, status,
continuations, recipes, registry reservations, results and the durable study queue
retain their original source. New historical `standard start --game kangaroo`
requests explain how to select the successor, rather than silently retaining
meaningless folds. Sticky-action and random-NOOP profiles are unchanged.
Historical source selections and asset trees are preserved byte-for-byte;
successor assets have explicit derivation and hash provenance. The common
`core`/`paper` installation pin is retained so already reserved starts keep
passing their original source admission. The separate `kangaroo` route admits
only the three successors. Use that family also for `execute` of a newly
reserved successor.

Installed exact successor source: `d88f9f967d83a7ca5a246667ebb35b91075138f1`, separate route `kangaroo`.
[Acceptance evidence](ACCEPTANCE.json).

Validation: six targeted unittest cases cover capsule exports, exact contract
validation, synchronous development and asynchronous submission, rejection of
protected folds, complete freeze/final lifecycle for all three successors,
original study/randomized contracts, separate source admission and future-only
dispatch. All simulation is synthetic. No learner, real game frames, native
model calls, seed allocation or evaluation reservation were used.

No historical results, consumed panels or run records were rewritten. This
maintenance does not authorize starting an experiment. Historical unsupported
APIs remain retained source selections; the A3.2-derived successor is the new
deterministic production entry point.
