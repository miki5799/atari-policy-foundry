# Seaquest learning report

Final entry: `policy.py` (v5). Only the standard library and instance memory are used.
The isolated evaluator captured the final source; no native state or external resources are used.

The policy always fires, tracks public objects across observations, pursues divers,
avoids short predicted collisions within measured movement bounds, surfaces at six divers
or low oxygen, and chooses a surface location safe over the patrol refill interval.

## Candidate selection

The initial v1 baseline averaged 3,545 on full seeds 0–3. Horizontal bounds (v2),
vertical bounds (v3), lane aiming and facing (v4), and surface forecasts (v5) were tested
as separate successive changes. Every source snapshot and public evaluation result is retained.

v5 versus v4 on identical seeds 0–5 and guard 10,000: four gains, two losses, no incomplete
pairs; mean return 81,573.33 versus
54,795.00; mean delta 26,778.33.
The vertical-motion v6 candidate initially improved two seeds but lost four of six after
broader testing (mean delta −15,105); it was rejected and never replaced v5.

All results are adaptive development data; repeated deterministic evaluations are not
independent evidence. Final supervisor seeds were not accessed.

## Final policy episodes

| Seed | Return | Decisions | Outcome |
|---:|---:|---:|---|
| 0 | 28,780 | 4,108 | game_over |
| 1 | 75,500 | 6,676 | game_over |
| 2 | 87,620 | 7,645 | game_over |
| 3 | 68,220 | 6,572 | game_over |
| 4 | 89,830 | 7,709 | game_over |
| 5 | 139,490 | 8,996 | game_over |
| 6 | 79,870 | 7,236 | game_over |
| 7 | 81,070 | 6,897 | game_over |
| 8 | 91,920 | 7,297 | game_over |
| 9 | 38,000 | 4,903 | game_over |

10 complete episodes, 0 incomplete. Mean complete return: 78,030.00; median: 80,470.00.
Seeds 0–5 use guard 10,000; seeds 6–8 use guard 15,000.
Seed 9, if present, uses guard 8,500 to fit the remaining native-frame budget.
Comparisons above use only matched guards. Incomplete returns, if any, are not counted as wins.

## Executable counterexamples

Recipes: `cases.json`, `surface_cases.json`, `transfer_cases.json`, `bob_cases.json`.
Test predicates and version 1 contracts: `repair_tests_v1.py`; replay runner: `run_suite.py`.
Final v5 passes the three original 80-decision survival contracts with no regression
against v4. It changes partial surface-refill failures to passes on seeds 2 and 4;
both candidates pass the full-delivery surface case. Prefix-conditioned local cases
do not establish natural reachability; the complete episodes provide separate checks.

The bobbing-lane case remains a failure for v5 and v6. Correct local clearance ranking
did not imply survival. This counterexample is preserved rather than reported as repaired.

Decision tests and fixed pre-execution interval predictions are stored in
`decision_bounds.json`, `decision_surface.json`, and `decision_bob.json`.
Strict interval rankings had no observed reversals; uncertain rankings remain unknown.

## Limits and stopping

Remaining possibilities include missile-aware attack planning, target persistence,
forecasting absent patrol respawns, and better escape paths near zero-diver surfacing.
These are hypotheses, not established improvements. Local diagnostics alone are
insufficient to promote another candidate without matched full episodes and broader checks.
Charged native frames: 984,991 / 1,000,000.
See `STOP.json` for the resource-based stopping decision and remaining alternatives.
