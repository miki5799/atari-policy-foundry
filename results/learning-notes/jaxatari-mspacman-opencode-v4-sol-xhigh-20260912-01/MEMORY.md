# Working Memory

## Selected Policy

- Final `policy.py` hash is `c24fd8783e787d01f1fc5194b1c490f8f1c65250d9db8f21454e34e4fea89848` (8411 bytes).
- Behavior: direct nearest pellet/ghost steering, remembers blink-visible powers, uses an empirical corner route bias, applies wall Dijkstra only after all four powers, and rejects inclusive-wall actions only when stationary with a normal ghost within 30 pixels.
- Exploration seeds 0-7: 2460, 4000, 5980, 3650, 4570, 3570, 780, 3610; mean 3577.5.
- Protected model-validation seeds 8-11 mean 4125; promotion seeds 16-19 mean 2845. All ended naturally.

## Supported Model

- In an open row, repeated cardinal input moves immediately and yields about one 10-point pellet per two decisions.
- The four first-maze powers blink at centers near `(10,21.5)`, `(150,21.5)`, `(10,153.5)`, `(150,153.5)`; memory is required while omitted.
- From lower-left approach `(5,155)`, three `UP` decisions caused 50 reward and blue ghosts; three `DOWN` decisions caused neither.
- Blue/white ghost collisions in one power phase pay approximately 200/400/800/1600. Chasing these chains dominates return.
- Wall rectangles are useful only as a local player collision approximation. They failed as a ghost reachability graph.
- Post-power Dijkstra added 23 pellet rewards on the sole repeatable all-power arrival but did not clear the maze.

## Rejected Changes

- All-phase wall routing, broad Euclidean avoidance, and graph-distance ghost exclusion reduced return.
- Hard velocity escape oscillated; soft velocity prediction produced the longest survival but lower mean return.
- Blue-only and selective-white chasing lost too much chain reward.
- Global and near-only cherry pursuit cost more route value than the 100-point cherry.
- True geometric power retreat trapped the player; the selected fixed vertical action is only an empirical route bias.
- Novelty steering, turn locks, requested-action stall penalties, explicit power seeking, and random tie breaking were dominated.

## Unresolved

- No episode cleared maze one, reached higher fruit, scored 10,000 for an extra life, or exposed a repeatable level loop.
- The frightened timer and ghost targeting state are unobserved; white sprite timing remains a major uncertainty.
- Exploration seed 6 remains a robust low-return counterexample despite several avoidance changes.
