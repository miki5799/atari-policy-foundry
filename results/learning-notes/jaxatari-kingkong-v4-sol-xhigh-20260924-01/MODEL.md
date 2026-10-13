# Predictive model

This registry contains only public-observation claims used in policy decisions.

## Validation summary

- Construction and tuning used exploration seeds 0–7. The selected policy was
  frozen at SHA-256 `48db20cc40fd3379305d38f11f6612f2d408fd840bdf42a49312f47ffe00b3c6`.
- `Environment.test_predictions` tested two unused checkpoint arrivals with an
  exact continuation and two replacement sticky streams apiece. Across the six
  reports, reward, player presence, upper-floor arrival, and termination targets
  were all exact. Endpoint player-y error was 0; the largest one-step y error
  was 2 pixels, within the preregistered tolerance.
- Frozen-policy model-validation seeds 8–11 returned 450, 550, 600, and 675
  (mean 568.75). Promotion seeds 16–19 returned 675, 600, 500, and 650
  (mean 606.25). No policy change followed either fold.

## Entries

### M1 — bottom right ladder ascent

- Status: supported
- Observable state: Player at y=212 with x=142 (tolerance 2); static ladder is
  visible at the right edge.
- Action or action sequence: `UP` for 26 decisions.
- Prediction: h=1 Player remains at y=212±2 with reward 0; h=26 Player is
  present at y=188±2, reward remains 0, and the episode is not terminated.
- Horizons: 1 and 26 decisions.
- Scope and known exclusions: bottom-to-first-floor ascent; does not predict
  bomb collision while entering or exiting the ladder.
- Evidence: construction checkpoint on a fresh seed-3 arrival; validation
  histories `f45e18bc57eaed8cf154a17fb61319f1:238`,
  `2dc8d384e7ac77e16f6e13fa0785b711:238`, and
  `b577d331f5e2cb3ed760c288ca1147b0:238`.
- Counterexamples: x=139 in the first baseline did not engage the ladder.
- Validation: exact continuation plus sticky seeds 6101 and 6102; all targets
  correct and endpoint y absolute error 0.
- Confidence and next falsification: high locally; test bomb-occupied exits.
- Policy dependency: preserved climbing candidate `climber_v6.py`, not the
  final return-maximizing farmer.

### M2 — center ladder ascent

- Status: supported
- Observable state: Player at y=188 with x=75 (tolerance 2) after a validated
  first-floor arrival.
- Action or action sequence: `UP` for 28 decisions.
- Prediction: h=1 Player is present at y=188±2 with reward 0; h=28 Player is
  present at y=164±2, reward 0, and the episode is not terminated.
- Horizons: 1 and 28 decisions.
- Scope and known exclusions: first-to-second floor center ladder; x=78 and 79
  are outside the observed engagement band.
- Evidence: validation histories `b73051d27414e9adeb666e2e17174533:329`,
  `5898160cd8002456d7c24e396cc7ed34:329`, and
  `2f56ec771938ceaf906f9726a4c6c4ef:329`.
- Counterexamples: baseline v2 stopped at x=78 and never ascended.
- Validation: exact continuation plus sticky seeds 6301 and 6302; all boolean
  and reward targets exact, h=1 y error at most 2, endpoint y error 0.
- Confidence and next falsification: high locally; test the corresponding
  center ladders above holed platforms.
- Policy dependency: preserved climbing candidate only.

### M3 — direction-primed bomb crossing

- Status: supported
- Observable state: two successive public observations are needed to match a
  Bomb/MagicBomb by category and nearby y and estimate horizontal velocity.
  A hazard is approaching when `vx<0, dx>0` or `vx>0, dx<0` on the Player floor.
- Action or action sequence: for a hazard on the right, walk left to x≤64 then
  right to x≥68, settle, and FIRE at dx 18..24. For a hazard on the left, walk
  right to x≥76 then left to x≤72, settle, and FIRE at dx -12..-7.
- Prediction: the arc crosses the approaching bomb, yields its raw reward, and
  normally leaves Player present after landing. A passed hazard resets priming.
- Horizons: reward within roughly 2–12 decisions after FIRE; landing/survival
  within roughly 15 decisions.
- Scope and known exclusions: horizontal bombs on the Player's current floor;
  simultaneous bombs and adverse sticky timing can still make a rewarded jump
  lethal.
- Evidence: final exploration `farmer_v5_all.json` contains 115 rewarded bomb
  crossings (95 reward-25 rows, one reward-50 row, 18 reward-125 rows) and only
  two observed rewarded-crossing deaths. Representative safe traces include
  `2fa520caf5d65a314d8231e663469b20:4267` rows 785–801 and
  `97d2d7040ad309c5b225fe3893cd94bf:4825` rows 445–461.
- Counterexamples: the superseded claim “FIRE always arcs right” is false.
  In `40f637da4ab6184451a98a5eeb336c3b:1957` rows 445–458, an unprimed jump arcs
  left, earns 25, then dies. A direct prep-toward policy also failed because it
  produced the wrong arc on one side (`farmer_v3_all.json`, seed 1).
- Validation: frozen-policy held-out folds produced 104 bomb crossings worth
  4700 raw points and returns of 450–675 on every seed. Exploration mean rose
  from 281.25 for the unprimed farmer to 584.375 for the primed controller.
- Confidence and next falsification: high for rate, moderate for individual
  survival; resample the two rare lethal crossing checkpoints under many sticky
  continuations.
- Policy dependency: this is the final policy's central behavior.

### M4 — normal and magic bomb rewards

- Status: supported
- Observable state: Bomb or MagicBomb crosses the Player during a jump; score,
  reward, and subsequent Player floor are public.
- Action or action sequence: a successful direction-primed FIRE crossing.
- Prediction: a normal bomb gives +25. A magic bomb gives +125 and boosts the
  Player to the next higher floor; two crossings in one decision can sum.
- Horizons: immediate reward; boost/landing over approximately 5–25 decisions.
- Scope and known exclusions: a reward does not prove survival; collision can
  be registered after a rewarded overlap.
- Evidence: exploration reward counts are `{25:95, 50:1, 125:18}` totaling
  4675. Promotion counts are `{25:42, 125:9, 250:1}` totaling 2425.
  `3fd0baf8ce4728ed3ee03f03bddbe2cb:3043` includes +125 boosts from y=212 to
  the y=188 floor.
- Counterexamples: none to reward magnitude; two exploration jumps rewarded
  before a subsequent death.
- Validation: magnitudes repeated across exploration, model-validation, and
  promotion histories.
- Confidence and next falsification: high; test whether a multi-bomb +250 event
  always produces only a single-floor boost.
- Policy dependency: the high-value magic events make farming dominate the
  unreliable completion route.

### M5 — final ladder does not complete under the tested control sequence

- Status: rejected
- Observable state: Player reaches the final center ladder near x=75, y≈30;
  Princess and Kong remain publicly visible.
- Action or action sequence: continue `UP`, with tested entry x=73..77, waits,
  lateral/FIRE/DOWN follow-ups, and replacement sticky streams.
- Prediction: rejected hypothesis was that continued UP reaches the Princess,
  pays the visible bonus, and starts a new phase.
- Horizons: 1–300 decisions from the final-ladder approach.
- Scope and known exclusions: this rejects the tested public control family,
  not the manual's existence of a completion mechanic.
- Evidence: `c6b901e961bb007d54f8340cec6c3f05:2210` reaches x=85,y=21 around row 1439,
  freezes, and loses the Player around row 1497 without a completion reward.
  `top_alignment.py` and `top_branches.py` reproduced this across valid entries,
  waits, post-entry actions, and sticky replacements.
- Counterexamples: none of the tested branches completed; the manual says a
  successful top arrival should award the remaining bonus.
- Validation: repeated branches were invariant in the decision-relevant result:
  no bonus award and death. No independent natural arrival completed.
- Confidence and next falsification: moderate; synchronize the final ascent to
  Kong's animation phase or identify an unobserved required route state.
- Policy dependency: the final policy avoids spending lives on this unresolved
  route; `climber_v6.py` preserves the non-dominated progression behavior.

### M6 — bonus timeout is a life terminal

- Status: supported
- Observable state: BonusPoints starts at 990 and counts down; Lives is shown
  during respawn and Player becomes absent on death.
- Action or action sequence: any continuation that does not complete the level.
- Prediction: reaching bonus zero kills the current man; up to three lives
  permit repeated farming windows.
- Horizons: one life / hundreds to thousands of decisions depending on pauses
  and emulator timing.
- Scope and known exclusions: some lives end earlier by collision; no extra-life
  threshold was observed.
- Evidence: game manual plus long farming histories, including seed 2 reaching
  the 5000-decision guard with 550 while most other episodes exhaust all lives.
- Counterexamples: none observed.
- Validation: full episodes on 16 exploration/protected seeds all show the same
  respawn/life accounting.
- Confidence and next falsification: high; test whether score milestones grant
  an extra life beyond the explored score range.
- Policy dependency: the controller maximizes repeatable crossings rather than
  waiting passively or pursuing the currently fatal top transition.
