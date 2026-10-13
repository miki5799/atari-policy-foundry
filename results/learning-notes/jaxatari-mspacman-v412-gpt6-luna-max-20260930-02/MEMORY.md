# Ms. Pac-Man capsule memory

## Selected controller

policy.py is the selected controller (SHA-256 b72319297769c75909b4d4ba0845f2986f007a315543b5a19242f573d2d8a6ba). It builds a waypoint graph from visible pellet centers, uses wall rectangles with a 5-pixel player margin to filter edges, routes to the nearest remaining dot, and makes a short ghost-gap correction using positions from the previous observation. It keeps target and ghost history on the policy instance.

The early pellet-only baseline, baseline.py (SHA-256 87f0bbfeb9d780459831d4eeb16b6d7b8e4dc93d47b3ee83b294590471c22888), repeatedly ran into ghosts and ended early. The selected policy won 23 of 24 paired complete development episodes; mean return was 2,204.2 versus 462.1, with one loss on seed 2. These are adaptive development results, not held-out validation.

## Useful observations

At seed 0 reset, 236 small pellet objects were visible. A graph filtered by the displayed wall rectangles retained 151 connected waypoints. The rectangles overlap some dot boxes and do not prove collision geometry: a short action probe showed RIGHT blocked at player center (126,106), while DOWN moved from there. Use observed motion to check geometry assumptions.

A close ghost can follow Pac-Man at nearly the same speed through a corridor. In seed 2, the selected policy kept a target behind Blinky and died at step 78 near the right side. Replanning after repeated safety overrides sometimes fixed this and sometimes sharply reduced full-episode return.

## Repair and model evidence

repair_cases.json, repair_tests.py, and repair_results.json contain three reproducible arrivals with nearby dangerous ghosts. On the 12-step survival window plus four-step handoff, the selected controller passed all three; the baseline lost a life within three steps in all three. The first version of the distance-based contract left seed 1 unknown, so the final suite uses the explicit survival-window predicate.

decision_test.json records a predeclared four-direction, four-decision prediction at the seed 0 arrival. All six pairwise clearance rankings were correct and observed regret was zero; predicted distances were too optimistic, and the result covers one arrival only.

Rejected matched challengers: an eight-decision risk horizon lost three of four selected seeds (mean delta -1,232.5); target replanning after three or five overrides lost four of six (mean deltas -178.3 and -206.7); bounded fruit pursuit lost three of four (mean delta -1,767.5). Keep policy.py as the winner.
