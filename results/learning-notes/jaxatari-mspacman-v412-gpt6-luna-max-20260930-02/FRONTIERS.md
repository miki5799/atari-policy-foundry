# Search portfolio and headroom

## Capability frontiers

| Frontier | Candidate | Evidence | Limitation / next test |
|---|---|---|---|
| Robust full-episode return | policy.py, SHA-256 b72319297769c75909b4d4ba0845f2986f007a315543b5a19242f573d2d8a6ba | 23 wins, 1 loss, 0 ties on paired complete episodes across all 24 development seeds; mean 2,204.2 versus baseline 462.1 | Adaptive development data only; seed 2 is the loss |
| Progression / deepest phase | policy.py | Highest observed return 5,100 on seed 17 | Maze clears and level depth were not retained as a separate metric |
| Survival / natural continuation | policy.py | Episode length reached 1,423 decisions on seed 17; baseline episodes ended in 131–285 decisions | All episodes eventually ended game over; survival mechanism is not isolated from route changes |
| Repeatable reward rate | policy.py | Full-episode scores improved on 23 seeds | Returns vary substantially by seed and are not independent validation |
| Perturbation robustness | policy.py | Three reproducible near-ghost arrivals passed a 12-step survival test and 4-step handoff | Prefix-conditioned local tests do not establish full-episode robustness |
| Held-out predictive accuracy | short ghost-gap model | Six of six action-pair rankings matched on one four-action branch | One natural arrival; distance estimates were optimistic |

## Headroom audit

- Current raw-return decomposition: 52,900 total return across 24 adaptive development episodes; 2,204.2 mean. The highest observed episode return was 5,100.
- Largest reachable but underused reward source: moving fruit. A bounded fruit pursuit experiment lost on three of four matched episodes and was rejected.
- Plausible qualitatively new mechanism: infer ghost routes at intersections and plan toward dots away from their likely arrival paths. The current model extrapolates only a few decisions.
- Extra-life, timer, level-loop or repeatability effects: no development episode reached 10,000, so the manual extra-life threshold was not tested. Later fruit values and maze transitions were not separately tracked.
- What presently prevents 2x, 5x and 10x return: repeated ghost collisions still end every complete episode, and one seed underperformed the baseline. The 5,100 maximum is less than half the 10,000 extra-life threshold.
- Cheapest next experiment if work resumes: record more natural arrivals where a ghost approaches from ahead, behind, or across a junction; test a path-aware ghost forecast against the short linear model before changing the episode policy.
