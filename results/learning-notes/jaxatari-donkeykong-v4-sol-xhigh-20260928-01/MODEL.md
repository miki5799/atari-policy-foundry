# Predictive model

Final policy SHA-256: `cea7525694c49256652168b26906a3e9d1244a45a85b811af0a5beb07ecc9abf`.
All claims below use only public object observations and action/reward histories.

## Validation summary

- Construction used reusable exploration seeds 0–7. The stable safe-zone
  precursor scored 21,500–27,700 over all eight seeds (mean 25,937.5).
- A predeclared `Environment.test_predictions` test used checkpoint
  `d46d790836ecc5a1260f919ae9e1ddeb` and three unused sticky continuations
  (101, 202, 303). At horizons 1 and 9 all reward, death, termination and
  phase predictions were exact; predicted minimum player y had absolute error
  1 pixel and was within the declared 12-pixel tolerance in all three runs.
- Model-validation fold 1 tested the safe-zone precursor on seeds 8–11:
  27,400, 26,200, 25,800, 25,600 (mean 26,250).
- The exact final policy was frozen before model-validation fold 2 and was not
  edited afterward. Fold 2 (seeds 12–15) returned 27,500, 21,400, 27,100,
  27,300 (mean 25,825).
- Promotion fold 1 (seeds 16–19) returned 27,000, 29,300, 27,100, 11,400;
  fold 2 (seeds 20–23) returned 28,900, 27,600, 25,800, 29,000. Combined
  promotion mean is 25,762.5. Seed 19 is the main robustness counterexample.

## Entries

### M1 — alternating ramp/rivet phase machine

- Status: supported
- Observable state: presence of `Rivet`, `Player`, `BonusPoints`, public
  player x/y, and instance-local stage memory.
- Action or action sequence: serpent through known ladder targets; FIRE starts
  playable states.
- Prediction: a completed ramp screen changes to an eight-rivet screen and a
  completed rivet screen changes back to ramps; each pair can repeat.
- Horizons: about 400–1,000 decisions per screen, full episode for repetition.
- Scope and known exclusions: transitions briefly omit playable HUD or player
  objects; those observations alone do not identify death versus transition.
- Evidence: `waittop.json`, `rivet_fixjump.json`, `rivet_topgate.json`;
  repeated bonuses in `234c83fc9dd5cf1de1bd396decd93880:4533` and the
  final 36,800 run `da2a66f53e7c7e9d4fbad92df62739c7:4452`.
- Counterexamples: none to alternation; later cycles change hazard timing.
- Validation: both model-validation folds and both promotion folds reach the
  repeated phase sequence on most episodes.
- Confidence and next falsification: high; falsify with a playable screen whose
  object vocabulary is neither phase or whose transition does not alternate.
- Policy dependency: top-level dispatch and persistent stage machines.

### M2 — first-barrel jump reward

- Status: supported
- Observable state: ramp stage 1, player x=74, a same-ramp barrel to the left
  with closing horizontal distance below 18 pixels.
- Action or action sequence: LEFTFIRE followed by eight LEFT decisions.
- Prediction: horizon 1 has reward 0 and no death; by horizon 9 cumulative
  reward is 100, no death/termination or phase change occurs, and minimum player
  y is approximately 145.
- Horizons: 1 and 9 decisions.
- Scope and known exclusions: first lower-ramp barrel encounter; not a claim for
  upper ramps or fireballs.
- Evidence: seed-7 checkpoint `d46d790836ecc5a1260f919ae9e1ddeb`.
- Counterexamples: none in the scored continuations.
- Validation: resampled sticky histories
  `8fe2bb8520da92f636a645587d947884:150`,
  `247f03948b5dc6ac0eb7a6f70ede24de:150`, and
  `ed5013011c419894ac1f7f9178876907:150`; all discrete targets exact,
  y error 1 pixel.
- Confidence and next falsification: high within scope; test natural arrivals
  on later ramp cycles.
- Policy dependency: stage-1 wait and jump trigger.

### M3 — later-cycle top-barrel drop and x=90 refuge

- Status: supported
- Observable state: ramp stage 5, upper barrel at y=45–66, whether it has
  reached x>=98, and whether the upper rail is currently empty.
- Action or action sequence: retreat to/wait at x=90 while an upper barrel is
  present; after it drops, move to x=105 and climb.
- Prediction: standing at x=105 is fatal on later cycles because the barrel can
  drop at x=106/y=59; x=90 remains clear, and approaching only after the object
  disappears avoids that collision.
- Horizons: 1–180 decisions.
- Scope and known exclusions: ramp stage 5; a 180-decision timeout remains for
  pathological missing detections.
- Evidence: deaths at decisions 2903/2921 in `stall_recovery_seed0.json`;
  the first-board counterexample showed the barrel can instead reach x=120.
  Corrected `retreat_wait_seed0.json` and `retreat_wait_seed2_7.json`
  scored 21,500–27,700 across seeds 0–7.
- Counterexamples: climbing early at x>=98 collided at player y=60
  (`early_topclimb_seed0.json`); freezing during approach collided at x=109
  (`safe_wait_seed0.json`).
- Validation: model-validation fold 1 mean 26,250 on unseen seeds 8–11.
- Confidence and next falsification: high for the two observed drop geometries;
  test whether still later levels add a third drop point.
- Policy dependency: ramp stage-5 safe-zone state.

### M4 — removed rivets are gaps; jump launch can be sticky-swallowed

- Status: supported
- Observable state: rivet row, direction, player x, crossings near x=52/104,
  jump counter, and consecutive public player y.
- Action or action sequence: directional FIRE at each first crossing, plus two
  FIRE-bearing follow-ups before plain directional follow-through.
- Prediction: plain movement over a removed rivet dies; a launched jump raises
  player y from 43 to about 38 and crosses. A single FIRE request may leave y
  unchanged under sticky actions, so follow-up FIRE reduces assumed launches.
- Horizons: 1–9 decisions per gap.
- Scope and known exclusions: public boxes do not prove collision geometry;
  fixed x values are route-specific.
- Evidence: `rivet_v1.json` versus `rivet_fixjump.json`; failed top-row
  arrival in `retreat_wait_seed0.json` at decision 2007 stayed y=43, while
  the successful retry at decision 2554 reached y=38.
- Counterexamples: retries do not eliminate every collision (promotion seed 19).
- Validation: exact final policy in model-validation fold 2 and both promotion
  folds; seven of eight promotion episodes returned at least 25,800.
- Confidence and next falsification: medium-high; compare one versus two retry
  decisions at cloned top-gap arrivals.
- Policy dependency: all rivet gap and fireball jumps.

### M5 — third-board row-2 phase gate and stationary pass

- Status: supported
- Observable state: count of completed playable rivet boards; row-2 fireball
  x and one-step x velocity; player at the right ladder or moving left.
- Action or action sequence: on board 3+, delay the right ladder until the
  row-2 fireball moves left past x=85; at x≈103, jump vertically when a
  left-moving fireball approaches from the right; resume left to ladder x=40.
- Prediction: immediate climbing makes the fireball reversal coincide with the
  mandatory x=104 gap landing. The gated climb plus stationary jump lets the
  fireball pass left and leaves it far right when x=40 is reached.
- Horizons: roughly 30–90 decisions; consequence measured over full episodes.
- Scope and known exclusions: only third-and-later rivet boards; first two use
  the validated direct climb.
- Evidence: repeated deaths at player (103,99), fireball (99–100,108) in
  `retreat_wait_seed0.json`; rejected rightward counter in
  `late_escape_seed0.json`; stationary pass reached x=42 with fireball x=118
  in `late_stationary_seed0.json`; corrected alignment scored 36,800 in
  `late_stationary_aligned_seed0.json`.
- Counterexamples: final seed 13 returned 21,400 and promotion seed 19 11,400;
  the rule does not solve unrelated ladder and ramp collisions.
- Validation: model-validation fold 2 and both promotion folds used the exact
  final rule without subsequent policy edits.
- Confidence and next falsification: medium; clone multiple natural board-3
  ladder arrivals and test stationary versus directional jumps.
- Policy dependency: late-board row-2 gate and vertical counter-jump.

### M6 — rejected timing alternatives

- Status: rejected
- Observable state: top rivet row or ramp stage-5 ladder.
- Action or action sequence: wait for velocity alone; climb when barrel x>=98;
  use a rightward row-2 counter-jump.
- Prediction: each was expected to increase hazard separation.
- Horizons: 10–200 decisions.
- Scope and known exclusions: diagnostic construction trials only.
- Evidence: `toprow_velocity_seed0.json` (10,200),
  `early_topclimb_seed0.json` (1,000), `safe_wait_seed0.json` (11,700),
  and `late_escape_seed0.json` (26,400 with boundary reversals).
- Counterexamples: all contradicted the intended separation in public traces.
- Validation: rejected before protected submission.
- Confidence and next falsification: high rejection for these exact rules.
- Policy dependency: none; they are absent from the final controller.
