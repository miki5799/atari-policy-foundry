# Predictive model

This is a falsifiable model registry, not a diary. Keep only decision-relevant
claims. A compact state machine or table is preferable to an elaborate model
that predicts less accurately.

## Validation summary

- Construction data: exploration seeds 0-7 and explicit branches; complete episodes
  were always rerun from reset after structural policy changes.
- Fixed right-action predictions were tested from checkpoint
  `b32a10b2010da71e69a93a58b5a39707` at horizons 1 and 4 under the saved sticky
  stream and sticky seeds 101 and 202. All reward tolerances and movement/death
  classifications passed; horizon-4 reward and pellet errors were both zero.
- Fixed power-entry/retreat predictions were tested from natural-arrival checkpoint
  `574ce7850de187f3c3da79ce1622ca58` at horizons 1 and 3. All classifications and
  reward tolerances passed under exact entry and sticky-seed-303 retreat.
- Protected model-validation fold 1 (seeds 8-11) was consumed once by frozen policy
  `c24fd87`: returns 4160, 6490, 2270, 3580 (mean 4125), all natural game-overs.

## Entries

### M1 - Cardinal motion and pellet cadence

- Status: supported
- Observable state: player box, pellet count, previous requested/executed direction.
- Action or action sequence: repeat an open cardinal direction.
- Prediction: motion begins within one decision; an open row yields about one 10-point pellet per two decisions.
- Horizons: 1 and 4 decisions.
- Scope and known exclusions: open corridor only; turns and death animation excluded.
- Evidence: construction trace seed 0; checkpoint `b32a10b2010da71e69a93a58b5a39707`
  exact and sticky histories `aa1370...:4`, `a23b60...:4`, `bcf7a3...:4`.
- Counterexamples: blocked `UP` at `(75,101)` continues the prior horizontal motion.
- Validation: three unused sticky continuations all had right motion, 20 reward, two pellets, no death
  at horizon 4; exact reward/pellet errors were zero.
- Confidence and next falsification: high locally; test turning windows in later mazes.
- Policy dependency: observed displacement updates `direction`; stalled movement invokes recovery.

### M2 - Power-pellet phase transition

- Status: supported
- Observable state: remembered blink-visible power centers, player center, and ghost categories.
- Action or action sequence: from player `(5,155)`, repeat `UP` versus repeat `DOWN`.
- Prediction: three `UP` decisions produce 50 reward and blue ghosts; three `DOWN` decisions produce neither.
- Horizons: 1 and 3 decisions.
- Scope and known exclusions: lower-left first-maze approach; sticky stream changes exact displacement.
- Evidence: natural checkpoint `574ce7850de187f3c3da79ce1622ca58`, histories `ba29a3...:72` and `38c245...:72`.
- Counterexamples: none in tested branches; blink-off observations omit the object but memory preserves it.
- Validation: both fixed branches passed reward, phase, displacement, and death predictions.
- Confidence and next falsification: high for this arrival; repeat at the other three powers and later mazes.
- Policy dependency: powers are remembered across blink-off frames and removed on the frightened transition.

### M3 - Frightened ghost chain rewards

- Status: supported
- Observable state: `BlueGhost`/`WhiteGhost` boxes and whether the current power phase has begun.
- Action or action sequence: steer toward the nearest frightened sprite until it disappears.
- Prediction: successive collisions in one power phase yield approximately 200, 400, 800, and 1600.
- Horizons: roughly 5-70 decisions after a power, arrival-dependent.
- Scope and known exclusions: the remaining power timer is unobserved; sprite color can change before arrival.
- Evidence: seed-2 direct history `e9d207...:710` records 200/410/400/800/1600; several other histories reach 800.
- Counterexamples: most phases end after one to three ghosts; white-only avoidance reduced mean return.
- Validation: protected seed 9 reached a 1600 event and 6490 return; protected seeds 8-11 all reproduced chains.
- Confidence and next falsification: high reward values, medium reachability; timer estimation remains missing.
- Policy dependency: frightened sprites replace pellets as direct steering targets, including blinking white sprites.

### M4 - Wall boxes as a player corridor approximation

- Status: supported with exclusions
- Observable state: player box, wall rectangles, two-observation stationary history, nearest normal ghost.
- Action or action sequence: at a threatened stall, reject one-pixel moves intersecting inclusive wall boxes.
- Prediction: this removes visibly blocked exits and changes action only when threat is within 30 pixels.
- Horizons: immediate action and complete episode.
- Scope and known exclusions: wall boxes overapproximate graphics; ordinary turn buffering must not use this test.
- Evidence: seed-5 dead-end window in `bb8fa0...:396`; legal-risk-30 evaluations `legalrisk30_v21*.json`.
- Counterexamples: unconditional geometry and ghost graph distance reduced return; 20-pixel and
  45-pixel threat horizons averaged 2833.8 and 3272.5, below the selected 30-pixel model.
- Validation: exploration seeds 0-7 mean 3577.5 versus 3003.8 without threat-conditioned legality;
  protected model-validation mean 4125 and promotion mean 2845.
- Confidence and next falsification: medium; seed 6 remains a low-return counterexample.

### M5 - Corner-power route bias

- Status: supported empirically, causal interpretation rejected
- Observable state: remembered power center, player/normal-ghost Manhattan distances, frightened phase.
- Action or action sequence: within 22 pixels of a power and no ghost within 65, request down for top powers and up for bottom powers.
- Prediction: route timing changes increase complete-episode ghost-chain return over the direct baseline.
- Horizons: until the next power and complete episode.
- Scope and known exclusions: this is not a universal retreat direction; lower-left is approached from below.
- Evidence: staged/post-nav candidate `015d0303`; exploration mean 3003.8 versus direct mean 2603.8.
- Counterexamples: true relative retreat was validated locally but reduced seeds 0-3 mean to 2625 by trapping the player.
- Validation: mechanism remained in frozen model-validation and promotion candidates.
- Confidence and next falsification: medium; distinguish route bias from ghost-luring on unseen corner arrivals.
- Policy dependency: final policy keeps the empirically superior fixed vertical request and does not claim it always retreats.

### M6 - Ghost velocity and maze-distance avoidance

- Status: rejected
- Observable state: category-matched ghost displacement, wall-derived legal pixels, player position.
- Action or action sequence: extrapolate ghost motion or route around shortest-path danger regions.
- Prediction: forecasted separation should lower deaths and raise return.
- Horizons: 1-12 pixels and complete episode.
- Scope and known exclusions: categories are stable while normal but sticky timing and hidden targeting are unknown.
- Evidence: hard velocity escape mean 702.5; maze-distance candidate mean 385 on seeds 0-3;
  soft velocity candidate `623ca90b` mean 3141 over seeds 0-7 versus 3577.5 incumbent.
- Counterexamples: one-frame displacement repeatedly induced oscillation; wall rectangles distort ghost reachability.
- Validation: complete episodes on all eight exploration seeds for the soft model; its longest episode was 1502 decisions.
- Confidence and next falsification: high rejection for return, but soft velocity remains a survival frontier.
- Policy dependency: none in the final policy; only static Manhattan repulsion remains.

### M7 - Fruit pursuit and maze progression

- Status: fruit pursuit rejected; progression hypothesis unresolved
- Observable state: fruit category/box, pellet count while `Player` is active, score and lives.
- Action or action sequence: globally or locally prioritize fruit; otherwise continue pellet routing.
- Prediction: a 100-point cherry pickup should add return only if route opportunity cost is below 100.
- Horizons: fruit lifetime and complete episode.
- Scope and known exclusions: only `Cherry` was observed because no tested episode completed maze one.
- Evidence: cherries persisted for 32-336 observations; global pursuit mean 2410 on seeds 0-3;
  near-30-pixel pursuit also harmed seeds 0 and 1.
- Counterexamples: small steering changes can lose a power chain, dominating the cherry value.
- Validation: complete exploration episodes; protected folds retained no fruit targeting.
- Confidence and next falsification: high rejection for cherry, low confidence for later 500-5000 fruit.
- Policy dependency: final policy ignores fruit; pellet-count increases reset remembered maze resources.

### M8 - Post-power pellet routing

- Status: supported narrowly
- Observable state: all four powers have been seen and removed, remaining pellet boxes, player/walls/ghosts.
- Action or action sequence: run wall-derived Dijkstra routing only after the remembered power set is empty.
- Prediction: the late router collects additional pellets without perturbing earlier power-chain trajectories.
- Horizons: remaining life and complete episode.
- Scope and known exclusions: only seed 2 reached this phase consistently; pellet geometry includes inaccessible-looking points.
- Evidence: power-wait seed 2 scored 5850 with 114 pellet rewards; post-nav scored 6080 with 137 pellet rewards.
- Counterexamples: all-phase wall navigation averaged about 2158 and never cleared a maze.
- Validation: post-nav behavior is present in model-validation and promotion candidates, but arrivals are sparse.
- Confidence and next falsification: medium-low; obtain multiple natural all-power arrivals and test phase completion.
- Policy dependency: final policy activates Dijkstra only under `powers_seen and not powers and not frightened`.
