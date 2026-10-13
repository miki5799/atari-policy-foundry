# Frostbite capsule result

Final artifact: `policy.py`, identical to retained candidate `v6.py`.

SHA-256: `a9261aeb34698e14b45450b1f2ef5e51165bed1a90a2f4d1f49f9d97baf86fb2`.

The policy uses only the documented object observation and instance memory. It
tracks ice and hazard motion, keeps an eight-decision jump timer, searches reachable
landing points with two-jump lookahead, and repositions when a route is obstructed.
After the igloo is complete, it uses measured FIRE reversal to prepare the doorway
approach on the top ice row, with a forecast of bear clearance. No third-party
packages, external files, experiment helpers, simulator state, clocks or global RNG
are used by the final policy.

## Matched development evidence

| Policy | Seeds | Decision guard | Observed returns | Native outcome |
|---|---|---:|---|---|
| Initial baseline v1 | 0, 1 | 20,000 | 12,620; 6,200 | Both game over |
| Selected v6 | 0, 1 | 20,000 | 129,270; 154,890 | Both decision guard |
| Conservative repair v8 | 0, 1 | 20,000 | 80,660; 108,570 | Both decision guard |
| Tracking-only repair v9 | 0 | 20,000 | 124,670 | Decision guard |
| Selected v6 | 2, 3, 4, 5 | 3,000 | 32,180; 29,830; 26,690; 33,450 | All decision guard |
| Repair v8 | 2, 3, 4, 5 | 3,000 | 32,110; 29,960; 17,150; 32,870 | Seed 4 game over; others guard |
| Repair v9 | 2, 3 | 3,000 | 32,180; 29,830 | Both decision guard |
| Final frozen entry | 6 | 1,000 | 4,980 | Decision guard |

The long v6 runs reached unrecoverable bear-contact states before their guards.
Their final scores are censored returns, not measurements of naturally completed
episodes. Native termination was not substituted with a learner-defined predicate.
The supplied comparison instrument reports these pairs as incomplete and provides
no completed-pair mean delta. All scores come from the reusable adaptive development
pool; no independent final-panel claim is made.

The retained policy achieved much higher observed scores than the baseline on the
matched long seeds. Further repairs were rejected when local success failed to
transfer to whole-policy returns. The tracking-only repair also lost 4,600 points
on the matched long seed and tied two broader seeds, so it did not replace v6.
Baseline repeats solely reproduced its result under matching guards.

## Reproducible repairs and model tests

`repair_cases_all.json` contains four recipes with exact public-prefix digests.
`repair_tests.py` supplies versioned executable predicates. `repair_v2.json`,
`repair_v8.json`, and `repair_v9.json` retain pass/fail/unknown outcomes and local
returns. The early cases cover a moving goose and narrow bottom ice; the late cases
cover dangerous bear arrivals before entering a completed igloo.

v8 passed all four cases, including two failures of v6, yet lost whole-policy
performance. v9 preserved both early cases and repaired the late seed-0 case, yet
its long score also fell. Prefix conditioning was explicitly observation-history
replay; it does not prove natural reachability by changed policies. No setup mismatch
or unknown was counted as a passing case.

Declared action-ranking tests are saved in `decision_test_v1.json`,
`door_mapping.json`, `door_probe.json`, `stall_probe.json`, `fire_probe.json`, and
the decision-test field of `repair_v9.json`. They include incorrect predictions:
safe first landings did not establish safe later routes, moving UP near a bear did
not rescue a compromised arrival, and the final open-loop reversal sequence earned
zero rather than its predicted positive reward. The latter correctly ranked above
immediate entry, which became trapped. These are local rankings, not optimal-policy
regret estimates.

The optional `before_trials` hook added to the local `repair.run_cases` helper runs
declared public `test_decisions` branches at the already-replayed setup, avoiding a
second expensive setup replay. It changes no test predicate or public permissions.

## Budget and stopping

998,587 of 1,000,000 native frames were charged, leaving 1,413. The final isolation
check verified the exact selected source hash. Useful next experiments would test
bear reversal or chase behavior during entry, entry-phase vulnerability, and
individual split-floe motion with richer memory. Reproducing a saved late case alone
costs more than 35,000 frames, and a matched long comparison costs much more.
The remaining budget cannot validate another replacement, so the retained policy
is left intact. Unused seeds and HNS thresholds were not stopping criteria.
