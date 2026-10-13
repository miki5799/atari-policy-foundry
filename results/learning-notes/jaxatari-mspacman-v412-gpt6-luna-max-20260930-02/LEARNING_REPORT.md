# Ms. Pac-Man learning report

## Selected policy and evaluation

Selected entry: policy.py, SHA-256 b72319297769c75909b4d4ba0845f2986f007a315543b5a19242f573d2d8a6ba. The comparison baseline was the pellet-only controller in baseline.py, SHA-256 87f0bbfeb9d780459831d4eeb16b6d7b8e4dc93d47b3ee83b294590471c22888. Both were evaluated in the isolated evaluator on the same explicit seed sets and equal decision guards. Seeds 0–1 used 1,000 decisions; seeds 2–23 used 2,000. Every episode ended naturally with game over; there were no guard-limited episodes.

The selected controller won 23 pairs, lost 1, and tied 0. Mean native return was 2,204.2 versus 462.1 for the baseline, a mean paired gain of 1,742.1. These 24 seeds are adaptive development data, not independent validation.

| Seed | Baseline return | Selected return | Delta |
|---:|---:|---:|---:|
| 0 | 610 | 5,070 | +4,460 |
| 1 | 460 | 1,550 | +1,090 |
| 2 | 500 | 290 | -210 |
| 3 | 320 | 580 | +260 |
| 4 | 560 | 2,730 | +2,170 |
| 5 | 540 | 2,530 | +1,990 |
| 6 | 470 | 810 | +340 |
| 7 | 530 | 3,780 | +3,250 |
| 8 | 600 | 2,800 | +2,200 |
| 9 | 300 | 1,950 | +1,650 |
| 10 | 630 | 800 | +170 |
| 11 | 160 | 1,780 | +1,620 |
| 12 | 480 | 1,360 | +880 |
| 13 | 250 | 3,760 | +3,510 |
| 14 | 420 | 990 | +570 |
| 15 | 590 | 2,990 | +2,400 |
| 16 | 490 | 1,500 | +1,010 |
| 17 | 550 | 5,100 | +4,550 |
| 18 | 490 | 2,220 | +1,730 |
| 19 | 430 | 1,420 | +990 |
| 20 | 410 | 2,200 | +1,790 |
| 21 | 470 | 2,700 | +2,230 |
| 22 | 530 | 2,340 | +1,810 |
| 23 | 300 | 1,650 | +1,350 |

## Policy finding

The baseline collected nearby dots but did not react to ghosts. The selected policy maintains a public waypoint graph and nearest remaining pellet target. It estimates short ghost motion from consecutive observations and, when the planned direction carries high near-term collision risk, chooses a lower-risk cardinal direction. The one loss, seed 2, shows that this local correction can still run into a ghost following through a corridor.

The local repair suite is in repair_cases.json and repair_results.json, with executable predicates in repair_tests.py. Across three reproducible danger arrivals, the selected policy passed an 8-step survival window plus a 4-step handoff; the baseline lost a life within 2–3 steps. The first distance-threshold contract left one candidate result unknown; the final version tests survival and reports all three arrivals as known.

The action-ranking experiment is in decision_test.json. On one seed 0 arrival, all six pairwise rankings of four fixed directions matched the observed minimum ghost gaps over four decisions. The predicted distances were optimistic, so only the ranking, not the magnitude, is supported.

## Rejected challengers

| Change | Matched full episodes | Result versus selected policy | Decision |
|---|---|---:|---|
| Extend ghost forecast from 3 to 8 decisions | Seeds 2, 4, 7, 10 | 1 win, 3 losses; mean delta -1,232.5 | Reject; longer linear extrapolation overreacted |
| Replan after 3 safety overrides | Seeds 2, 4, 7, 10, 14, 20 | 2 wins, 4 losses; mean delta -178.3 | Reject; recovered seed 2 but reduced returns elsewhere |
| Replan after 5 safety overrides | Same six seeds | 2 wins, 4 losses; mean delta -206.7 | Reject; same tradeoff |
| Chase visible fruit when value exceeds estimated detour | Seeds 0, 4, 7, 13 | 1 win, 3 losses; mean delta -1,767.5 | Reject; fruit pursuit disrupted safer dot routes |

The detailed model claims and limitations are in MODEL.md. Helpful map and behavior observations are in MEMORY.md.

## Stop point

At stop, the broker reported 167,113 of 1,000,000 native frames charged and about 2,282 seconds remaining. All 24 development seeds had been used. Repeating unchanged deterministic policies on these seeds would reproduce outcomes, not add independent evidence. The longer forecast, two target-replanning thresholds, and fruit pursuit all failed to improve mean return on their matched sets. Further work could test ghost paths through intersections, later maze transitions, and high-value fruit, but those require new decision models and the final evaluation panel is unavailable to the learner. The selected controller has the clearest return evidence and remains the entry policy for freeze.
