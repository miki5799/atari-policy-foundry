# Search portfolio and headroom

Preserve non-dominated candidates even when they are not the current return
incumbent. Every claim needs a policy hash/file and reproducible public evidence.

## Capability frontiers

| Frontier | Candidate | Evidence | Limitation / next test |
|---|---|---|---|
| Robust full-episode return | `policy.py` / `c24fd87` | Exploration 0-7 mean 3577.5; model-validation mean 4125; promotion mean 2845 | High variance, no maze clear |
| Progression / deepest phase | `policy.py` / `c24fd87` | Seed 2 consumed four powers and reached 108 active pellets remaining; post-nav added 23 pellet rewards | No phase 2 arrival |
| Survival / natural continuation | `policy_predictive.py` / `623ca90b` | Exploration seed 3 lasted 1502 decisions | Mean return 3141, below incumbent |
| Repeatable reward rate | `policy.py` / `c24fd87` | 200/400/800 chains recur; 1600 seen on exploration seed 2 and validation seed 9 | Most powers yield only 1-3 ghosts |
| Perturbation robustness | `policy.py` / `c24fd87` | Complete episodes on 16 exploration/protected seeds; fixed predictions passed sticky seeds 101, 202, 303 | Seed 6 exploration return 780 |
| Held-out predictive accuracy | M1/M2 with `policy.py` | 3 motion continuations and 2 power branches passed all declared tolerances/classifications | Local horizons only |

## Headroom audit

- Current raw-return decomposition: pellets contribute 10 each, powers 50, observed cherries 100, and ghost chains 200/400/800/1600. High episodes are dominated by ghost chains, not pellet count.
- Largest reachable but underused reward source: the fourth ghost on each of four powers; a theoretical four complete chains are 12,000 before pellets.
- Plausible qualitatively new reward/progression mechanism: finish maze one, then exploit higher-value fruit (500-5000) and repeated later mazes.
- Extra-life, timer, level-loop or repeatability effects: 10,000 grants a reserve life, but the best observed return was 6490; no timer estimator or level loop was reached.
- What presently prevents 2x, 5x and 10x return: incomplete chains, three-life attrition, no maze clear, and no access to later fruit/extra life.
- Cheapest experiment that could change the answer: collect several natural all-four-power arrivals and compare post-power corridor coverage policies for roughly 40,000 native frames.

## Preserved Candidates

- `c24fd87` (`policy.py`): selected return/robustness incumbent; threat-conditioned inclusive legality at 30 pixels.
- `e9ac189d` (`policy_leftinit.py`): alternate opening; 5500 on seed 0 and 3920 on seed 6, but 3179 exploration mean.
- `623ca90b` (`policy_predictive.py`): soft ghost-velocity survival candidate; longest run 1502 decisions, 3141 mean.
- `015d0303` (`policy_postnav.py`): staged direct plus post-power routing before threat-conditioned legality; 3003.8 mean.
- `3c8573cf` (`policy_blueonly.py`): conservative white-ghost handling; useful survival idea but lower seed-0-3 mean 1937.5.
