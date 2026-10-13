# King Kong learning report

Final artifact: `policy.py`, source-identical to the isolated tested `phase1.py`.
It moves right, climbs one floor, scores bombs near the right edge, and delays a new jump when an observed bomb is predicted to arrive during landing. Magic lifts are tracked from observed landings. Upper arrivals use the learned ladder and hole controller.

On matched seeds 0–7 (guard 10000), mean raw return improved from 1237.5 to 1434.38. There were five gains, three losses, and no incomplete pairs.
Including broader seeds 8–11, all 12 episodes ended in native game-over: mean 1577.083333, median 1575. These are adaptive development data, not independent final-panel evidence. HNS has no established reference here.

| Seed | Raw return | Decisions | Outcome |
|---:|---:|---:|---|
| 0 | 1000 | 4369 | game_over |
| 1 | 2150 | 5169 | game_over |
| 2 | 1350 | 5169 | game_over |
| 3 | 1350 | 4357 | game_over |
| 4 | 1575 | 4491 | game_over |
| 5 | 1575 | 5169 | game_over |
| 6 | 1050 | 5169 | game_over |
| 7 | 1425 | 4406 | game_over |
| 8 | 2025 | 5169 | game_over |
| 9 | 1675 | 4362 | game_over |
| 10 | 1725 | 5169 | game_over |
| 11 | 2025 | 5169 | game_over |

Seeds 0–9 used a 10000-decision guard; seeds 10–11 used 6500. Every episode completed before its guard. All five result files carry the same frozen policy hash.

Six executable recipes are retained in `cases.json`; their versioned predicates are in `repair_tests.py`.
The final controller passes the left-hole case. It repairs the original edge-landing failure and an earlier second natural arrival. Both strategies fail the second arrival after its jump has already been committed. Both also fail the old unsafe-climb fixture, and both have unknown outcomes on the center-climb milestone under the scoring strategy. Unknown outcomes are not passes.

Declared branch rankings and failed mechanism hypotheses remain in the decision reports. The last precommitment ranking test got all three alternative pairs correct. Local tests supplement the full episodes and do not prove universal survival.

Higher starting floors, left-edge scoring, early rescue attempts and fully event-timed jumping were rejected. The retained incumbent is `farm1.py`. The tested winner is `phase1.py`; final `policy.py` is identical.

Used 990,065 of 1,000,000 native frames; 9,935 remain. `STOP.json` explains why the remaining frame budget cannot validate another promotion.

Frozen policy SHA-256: `4d34ad44ffa25c062e6cea9c127a161a1d8b8922ba250fd0de3e096e7d532796`.
