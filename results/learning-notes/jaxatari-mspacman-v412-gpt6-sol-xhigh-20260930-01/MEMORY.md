# Ms. Pac-Man development findings

Final entrypoint: `policy.py` (SHA-256 `97869fa78b449d667167b0316bb926417e16b23782362c77340c6aa619dd9731`).

## Controller and tested mechanisms

- A wall rectangle is useful as an approximate clearance constraint, but the native controller queues a requested turn and may continue its previous direction until the opening. A one-pixel free-space BFS that queued a turn within eight pixels raised seed 0/1 returns from 720/520 to 1510/1660.
- Frightened ghost pursuit is the largest observed reward source. Pursuit within 100 path pixels outperformed the 70-pixel version on the 16 matched development seeds (mean 4354 vs 3608). Raising the target bonus above 120 had little effect because it already dominates ordinary pellets; restricting pursuit to 30 or 50 pixels lost points.
- A local collision check using observed ghost motion improved survival when it overrode only imminent hazards. Adding a four-pixel queued-turn projection raised the 24-seed complete-episode mean from 4306 (`shield_8.py`) to 4922 (`candidate_v17.py`): 16 gains, 6 losses, 2 ties, mean paired delta +615, median +120. The largest losses were seed 1 (-5800), seed 9 (-4200), and seed 16 (-1810); the largest gain was seed 22 (+6870). All 48 compared episodes ended in native game over before the 5000-decision guard. A final isolated `policy.py` check reproduced seed 0's 5640 and the same source hash.
- Public pellet-count resets indicate one maze clear each on seeds 22 and 23 for the final policy; the other 22 runs did not clear a maze. This is a separate progression measure from score.

## Counterexamples and model limits

- `repair_cases.json` holds six replayable prefix recipes with versioned predicates in `repair_tests.py`. Against `shield_8.py`, the final policy changed the seed-0 white-flash case from fail to pass over 30 decisions (100 local return), preserved the seed-1 ghost-opportunity pass and seed-16/23 survival passes, and still failed the seed-6 white-flash and seed-20 tunnel cases. These are prefix-conditioned local tests; full episodes above provide the selection evidence.
- `decision_tests.json` contains predeclared three-action model rankings at the initial state and a left-wall corner. Tested rankings were correct where ordered; the initial UP action returned 30 despite a zero-reward prediction because the native controller continued its previous direction. Wall clearance predicts reachability only approximately.
- Larger static ghost exclusion, a broad sprite-box shield, unconditional fleeing after the first white flash, and a lead target based on frightened-ghost velocity had mixed or lower complete-episode returns. The policy does not model tunnel wrap, fruit schedules, native ghost targets, or an exact power timer.
