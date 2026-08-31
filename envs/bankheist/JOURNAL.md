# Journal: bankheist

- env / date / model: bankheist / 2026-08-31 / claude-opus-5
- base commit: 219ea1aa189950c6f59f3d705415dfc6b5ba5057 (main, "Add the run prompt")
- incumbent: `policies/driver.py` — IQM 687 / median 650 / min 470 / 4.3 deaths
  on probe+search (15 seeds)
- frozen as: `driver-v1` (af98bed32af4)
- held-out: **burnt** 2026-08-31 — median **630**, IQM 618, min 280, max 1290,
  4.15 deaths/episode over 20 seeds, all terminated. The search panel said
  650/687, so nothing here was fitted to the seeds it was tuned on.

The manual was written from the 20th Century Fox booklet; everything else
started from `arcade.newenv bankheist --check`.

The run had one shape. Bank Heist reports no wall objects at all, so the first
question was the maze, and every counterexample after that was a version of the
same failure: **the planner fencing itself in, running out of route, and then
running out of gas.** Twenty of twenty deaths on the probe panel were in the
no-route mode with the nearest cop 36-40px away.

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | The car drives right until it hits a wall and then alternates two blocked directions forever | The greedy axis rule re-derived the blocked direction every decision, so retiring the *preference* achieved nothing | Retire the request that actually failed, and only clear it on movement along that request's own axis — sliding on to a junction is not progress | first movement past the first wall |
| 2 | The flood fill returned 1467 cells and the map was full of holes | The car slides to the next junction before turning, so a fixed two-decision hold from each cell records almost no turns | Hold until the position stops changing and record every position passed through | a map the planner can use |
| 3 | Every death in the no-route mode, nothing within 36px | One-cell gaps in a maze of one-cell corridors disconnect the graph; the car is stranded in a component with no bank in it and the tank empties | Dilate the carried map by one cell and let edge retirement retire what is not really open | median 360 → 500 |
| 4 | Long stretches with no bank on the screen at all | Robbing a bank removes it and adds a cop; the banks come back only when a cop is destroyed. There is nothing to drive at but a cop | Hunt cops when no bank is reported | fires, but see #5 |
| 5 | The hunt never returned a route | The clearance that keeps the car off a cop also fences off every cell a route to it must pass through | Target a 12-22px ring around the cop instead of the cop | min 70 → 260 |
| 6 | Still fenced in whenever three cops are out | The same mechanism at the level of a constant: a wide clearance and three chasing cops leaves no route anywhere | Narrow the clearance to 12px | IQM 528 → 687, median 490 → 650 |

## Rejected

| Hypothesis | Result |
|---|---|
| With no route, steer by the bearing to the nearest bank | Decisively wrong: 70 against 520, 14 of 15 seeds. It drives into a wall and stops there. Running away from the cops is worse-informed and much better, because it keeps the car moving until a route exists again. |
| An optimistic search off the carried map | IQM 476 → 331, and it cost a full lattice search a decision. A search over a maze it cannot see plans through walls. |
| Tuning the dynamite fuse | 16/22/30 → IQM 454/528/508. Flat, and nothing in this run has established that the dynamite ever destroys a cop. |
| A wider clearance is safer | 12/14/18/22/24/32 → IQM 687/578/637/468/528/454. The whole run says the opposite: clearance is what strands the car. |

## Next step (a hypothesis, not an instruction)

The framing this finished on is "stay routable", and it has taken the run from
0 to 630. It is probably close to exhausted: the deaths are all gas, and gas is
spent on the driving that the routing does.

The manual's largest mechanism is untouched. The upper-right passage leaves for
the next town; leaving refills the tank, and leaving after nine banks pays a
bonus of 93, then 186, then 279, then 372 on level 1 alone — more than this
controller scores in a whole episode. It also resets the cop count. Nothing in
this run has located the exit cell, and `town.map` is town 1 only, so the honest
first step is a probe that drives out of town 1 and fills town 2: it settles
both whether one carried map is enough and where the exit is.

The weak assumption underneath everything above is that the carried map is
worth carrying at all. It is town 1's, the towns are near-identical but not
equal, and the off-map fallback was measured and is bad. If most of an episode
is spent in towns 2-4, the map is a liability rather than an asset, and nothing
here has measured which town the car spends its time in.
