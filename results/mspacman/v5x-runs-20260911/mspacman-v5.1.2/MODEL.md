# Predictive model

## Validation summary

Construction used complete exploration episodes on seeds 0--7 and exact public history windows. A prediction fixed before execution was tested from a fresh seed-7 arrival after 12 policy decisions (`ec0a0373ef7cd9f811283f2e0d495214:20`). At horizons 1 and 8 under repeated LEFT, maximum player displacement was exactly 4 pixels/decision, no life was lost, wall geometry was unchanged, and reward was 10 and 40 respectively (both within the declared 10/40 tolerances). Protected folds are recorded after consumption.

## Entries

### M1 — cardinal action-repeat motion

- Status: supported
- Observable state: successive Player semantic-box centres and current Wall rectangles.
- Action or action sequence: a cardinal action, repeated for one to eight decisions.
- Prediction: an unobstructed player moves at most 4 pixels per decision; a blocked perpendicular request may preserve prior corridor motion or wait for native turn alignment.
- Horizons: 1 and 8 decisions.
- Scope and known exclusions: death/reappearance frames and tunnel wrap; semantic walls are only an approximate collision instrument.
- Evidence: seed-0 construction trace; prospective report history `ec0a0373ef7cd9f811283f2e0d495214:20`.
- Counterexamples: at `(128,10)` the wall-derived pixel graph considered LEFT nearly blocked even though DOWN could be buffered at native centre x=126; per-step replanning caused reversals.
- Validation: unused seed-7 arrival, max step error 0 at horizons 1 and 8; same-maze exact at both.
- Confidence and next falsification: high for speed, medium for turns; test buffered perpendicular inputs at several maze junctions.
- Policy dependency: wall-derived BFS and six-pixel momentum-open check.

### M2 — escape-aware ghost exclusion

- Status: supported
- Observable state: Player centre, visible normal-ghost centres, wall-derived walkable set, previous player centre.
- Action or action sequence: route to visible/remembered reward with normal ghosts excluded.
- Prediction: when the player starts inside the exclusion ring, allowing pixels whose distance is at least the starting distance preserves an escape route; rejecting all inside-ring pixels disconnects escape and triggers unsafe fallback.
- Horizons: immediate route choice through roughly 2--9 decisions (35 pixels at about 4 pixels/decision).
- Scope and known exclusions: Euclidean rather than maze distance; no ghost velocity or hidden targeting mode; simultaneous multiple ghosts can invalidate monotonic distance.
- Evidence: baseline v0 seed 0 `af194cefc25e410dc1b1c419d297be57:538` returned 1390. Over-conservative v1 returned 190. Escape-aware radius-25 v4 returned 5010 on seed 0; radius-35 v5 returned 1890/1290/830/1520 and 3700/4610/390/510 on seeds 0--7.
- Counterexamples: radius 40 disrupted profitable routes (1900/400/1270/1350 on seeds 0,4,5,6); danger can still approach head-on between observations.
- Validation: eight complete natural exploration episodes for radius 35, mean 1842.5, range 390--4610. Frozen model-validation seeds 8--11 returned 3890/3170/3800/2150 (mean 3252.5); frozen promotion seeds 12--15 returned 520/620/970/520 (mean 657.5).
- Confidence and next falsification: medium; compare graph-distance/velocity-aware risk without hard-disconnecting starts.
- Policy dependency: primary radius 35, relaxed radius 18, and monotonic escape clause.

### M3 — power pill and edible-ghost reward phase

- Status: supported
- Observable state: PowerPellet (intermittently absent while blinking), category switch from named ghosts to BlueGhost/WhiteGhost, score delta.
- Action or action sequence: route to remembered pill, then shortest safe route to edible ghosts.
- Prediction: pill collection yields 50 and creates a long edible phase; consecutive catches can yield 200, 400, 800, 1600 on one pill.
- Horizons: 1 decision for pill reward; observed edible pursuit up to 65 decisions.
- Scope and known exclusions: timer is hidden, ghost identities are lost when blue, and WhiteGhost expiry risk is not identified.
- Evidence: seed-0 v4 history `07bbe5343e117f6452c5e3b9633631a9:1006` contained a 200/400/800/1600 chain and total 5010; seed-5 v5 contained two 200, two 400, one 800 and one 1610 combined event, total 4610.
- Counterexamples: immediate pill use often catches zero or only two ghosts; waiting at the corner to bait ghosts (v13) reduced seed-0 return to 1240.
- Validation: repeated multi-ghost rewards on seeds 0, 4 and 5; exact chain frequency not held out.
- Confidence and next falsification: high for scoring, medium for pursuit duration; predict expiry from elapsed blue/white observations.
- Policy dependency: remembered blinking pills and edible-ghost priority.

### M4 — blink memory and consumption cleanup

- Status: supported
- Observable state: visible PowerPellet coordinates, Player centre, PlayerScore history.
- Action or action sequence: retain last visible pill while it blinks; discard near traversal/score gain.
- Prediction: memory maintains pursuit through blink-off frames, while a >=50 score gain within 24 pixels identifies likely consumption.
- Horizons: successive observations until pill consumption.
- Scope and known exclusions: a nearby ghost reward can also exceed 50; distance guard limits false deletion.
- Evidence: seed-0 diagnostic steps 36--50 showed four remembered pills, bottom-right removal near `(150,153)`, then reward 50; removing memory entirely reduced return from 5010 to 1320.
- Counterexamples: long zero-reward loops remained unchanged after stronger cleanup, so stale pill state was not their cause.
- Validation: v8 reproduced the v4 seed-0 5010 trajectory exactly after score-based cleanup.
- Confidence and next falsification: medium-high; test pill blink periods and simultaneous reward events on later mazes.
- Policy dependency: `known_power` reward goals.

### M5 — corner bait before power pill

- Status: rejected
- Observable state: player within 18 pixels of remembered pill and nearest normal ghost distance.
- Action or action sequence: move away/hold until a ghost is within 45 pixels.
- Prediction: clustering ghosts before activation should increase chain reward.
- Horizons: tens of decisions before and after activation.
- Scope and known exclusions: tested on bottom-right first-maze corner only.
- Evidence: manual claim motivated test; v13 seed 0 `f61d04b46f748851462f192bc4333368:538`.
- Counterexamples: the corner had one exit and waiting allowed ghosts to seal it; return fell to 1240 versus 5010 incumbent route.
- Validation: rejected on exact matched seed-0 complete episode.
- Confidence and next falsification: high rejection for corner holding; moving bait loops near multi-exit pills remain untested.
- Policy dependency: none.

### M6 — observed-motion stall recovery

- Status: supported
- Observable state: exact Player centre unchanged across consecutive observations, wall-derived local exits, visible normal-ghost centres.
- Action or action sequence: after two unchanged observations, try a different locally walkable cardinal exit ranked by ghost distance and cycle while stuck.
- Prediction: true native-blocked requests at `(150,130)`, `(126,10)` and similar locations terminate instead of persisting for 79--81 decisions.
- Horizons: 2--6 decisions after detected lack of motion; complete-episode impact.
- Scope and known exclusions: may perturb intentional waiting or brief turn alignment; no explicit death-animation phase is observed.
- Evidence: protected promotion histories exposed repeated exact-position stalls. The structural fix was evaluated only on reusable seeds: final v15 returns 2010/1150/1380/1680/4190/3410/2270/780 versus precursor 1890/1290/830/1520/3700/4610/390/510.
- Counterexamples: seed 5 fell 4610 to 3410 and seed 1 fell 1290 to 1150; a three-unchanged-observation variant was worse on seeds 0/4/5/6 (11130 total versus 11880).
- Validation: eight natural exploration episodes, mean 2108.75 versus 1842.5 (+14.4%); six of eight seeds improved and minimum rose from 390 to 780. This post-promotion change has no unused protected fold.
- Confidence and next falsification: medium; exact checkpoint replay at each stall arrival should measure escape probability and downstream route changes.
- Policy dependency: `stuck_steps` alternate-exit controller.
