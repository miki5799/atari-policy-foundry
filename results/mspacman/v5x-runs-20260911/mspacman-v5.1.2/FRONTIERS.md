# Search portfolio and headroom

Final artifact: `policy.py`, SHA-256 `d15fe81356730afa72bfb715f2beff6672336ec6b85faf85f537a192de3499e7`.

## Capability frontiers

| Frontier | Candidate | Evidence | Limitation / next test |
|---|---|---|---|
| Robust full-episode return | `policy.py`, radius-35 plus stall recovery | Natural seeds 0--7: 2010, 1150, 1380, 1680, 4190, 3410, 2270, 780; mean 2108.75 | Post-promotion change lacks another protected fold; no maze clear |
| Progression / deepest phase | radius-35 candidate | Up to 85 ordinary pellets plus 3 pills in seed 5; no detected >100-pellet reset | Route stability / native turn model blocks completion |
| Survival / natural continuation | radius-25 precursor | seed 0 survived 1006 decisions, return 5010; every reported episode ended naturally | Lower mean; three lives still exhausted before clearing maze |
| Repeatable reward rate | radius-35 candidate | seed 5: 4610/643 = 7.17 raw points/decision; seed 4: 4.44 | Dominated by rare ghost chains |
| Perturbation robustness | `policy.py` | Eight deterministic no-op starts, range 780--4190; mean 2108.75 and six improvements versus no recovery | Two seeds regress; protected promotion was on precursor |
| Held-out predictive accuracy | M1 prospective prediction | `ec0a0373ef7cd9f811283f2e0d495214:20`: motion error 0, phase/life exact, rewards within tolerance at h=1,8 | Does not validate ghost targeting or turn acceptance |

## Preserved non-dominated candidates

- Radius 25: eight-seed mean 1416.25, but seed-0 maximum 5010 and 1006-decision survival. This is the peak-return/survival frontier despite lower expected return.
- Radius 35 without stall recovery: eight-seed mean 1842.5 and 4610 peak; frozen model-validation mean 3252.5 and promotion mean 657.5.
- Radius 35 plus two-observation stall recovery (`policy.py`): eight-seed mean 2108.75, minimum 780, peak 4190. This is the final robust-return incumbent.
- Radius 40: rejected for return; representative seeds 0/4/5/6 mean 1230.
- Corner-bait v13: rejected, seed-0 return 1240.

## Headroom audit

- Current raw-return decomposition: strong runs score roughly 850--1200 from dots, 150--200 from pills, and up to 3000+ from edible-ghost chains; fruit was not reliably captured.
- Largest reachable but underused reward source: four-ghost chains at each of four power pills (up to 12,000 per maze) and transient fruit/pretzel rewards.
- Plausible qualitatively new reward/progression mechanism: stable native-junction route memory could clear all ~236 pellets, reach later fruit values, and repeat mazes instead of circling cleared corridors.
- Extra-life, timer, level-loop or repeatability effects: 10,000 grants an extra life, but the best exploration return 5010 never reached it. Maze completion and later fruit escalation were not achieved.
- What presently prevents 2x, 5x and 10x return: 2x needs repeatable ghost chains; 5x needs first-maze completion plus 10,000-life feedback; 10x needs repeated later mazes and high-value fruit/ghost cycles.
- Cheapest experiment that could change the answer: persist a selected route through native turn alignment and test it from the diagnosed `(128,10)` loop arrival, then confirm a full natural episode.
