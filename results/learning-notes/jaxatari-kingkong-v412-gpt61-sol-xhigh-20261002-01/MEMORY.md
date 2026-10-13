# Public learning notes

All findings below use this capsule's public observations and development seeds.
No historical policies, simulator data or hidden final seeds were accessed.

## Mechanics measured

- The startup takes about 147 decisions; missing Player is handled with NOOP.
- Walking moves about one visible pixel per decision, with a three-pixel sprite
  anchor shift when direction reverses. Climbing advances about one vertical
  pixel per decision (alternating two-pixel updates).
- Standing Player y is platform y minus 15. Ladders require direction-dependent
  visible alignment. LEFT approach targets ladder x; RIGHT targets x plus 3.
- Jump spans approximately 13 moving decisions, rising 12 pixels. Direct FIRE
  after LEFT unexpectedly jumps right; LEFT, NOOP, FIRE preserves left motion.
  Air steering does not change the committed direction. These were branch tests,
  not claims derived from the manual.
- Bomb horizontal speed was 2 pixels/decision initially, then 4 after a rescue.
  Rescues observed here replenish lives and increase difficulty; the observed raw
  reward comes from bomb jumps rather than the manual's promised rescue bonus.
- Waiting directly beneath an approaching upper-floor bomb can be fatal because
  it may descend the ladder. Waiting away from the ladder is a better hypothesis.

## Retained candidates and evidence

- baseline-v1 stalled at center ladder and scored 0 on seeds 0,1.
- aligned-v4 scored 50,325 on seeds 0,1, full game-over episodes (guard 10000).
- jump-v5 scored 175,125,450,100 on seeds 0..3 (guard 10000).
- nav-v6 corrected a screen-edge navigation stall: 450,125,875,50.
- risk-v7: 200,775,275,1400. Matched v6 comparison: two gains, two losses,
  mean +287.5. This is adaptive development evidence, requiring broader testing.

Cases are executable recipes in cases.json, with predicates in repair_tests.py.
Initial model hypotheses that failed are retained in ladder_decisions.json,
branch_decisions.json and jump_direction_decisions.json. The first ladder test
was unknown for the stalled baseline, not a passing result.

## Final selection

- Continuous scoring at the right edge beat climbing. Starting one floor above
  the ground improved its eight-seed mean from 968.75 to 1237.5 (six gains, two
  losses). Starting two or five floors higher and early rescue attempts failed
  to improve the retained winner and were not promoted.
- Timing every jump from nearby objects reduced complete-episode scores. Its
  first implementation also misread a magic jump's apex as another floor.
  Updating remembered floor only on landing repaired that local perception
  failure, but did not justify promoting the globally weaker timed policy.
- Final phase-edge-1 keeps continuous jumping, delaying briefly on the ground
  when an approaching same-floor bomb is predicted to coincide with the next
  landing. It scored 1000,2150,1350,1350,1575,1575,1050,1425 on seeds 0..7:
  mean 1434.375 versus 1237.5 for the incumbent, five gains and three losses.
- Broader isolated checks on seeds 8..11 scored 2025,1675,1725,2025. All twelve
  episodes ended in native game-over. Mean over seeds 0..11 is 1577.0833.
  These are adaptive development results; no final-panel or HNS claim is made.
- policy.py is byte-identical to the tested phase1.py. All five final evaluation
  jobs have policy hash 4d34ad44ffa25c062e6cea9c127a161a1d8b8922ba250fd0de3e096e7d532796.
- The original landing-bomb case changed fail to pass, with local return 25 to
  150. The left-hole case passes both policies. The center-climb milestone is
  unknown for both scoring strategies; both fail the old unsafe-climb fixture.
  Unknown outcomes are not counted as passes. Whole-episode improvement drives
  selection despite the retained climb counterexample.
- A second natural edge arrival (seed 7, decision 532, floor y=188) reproduces
  an unresolved failure for both incumbent and final policy. Its recipe is the
  fifth case, with natural_edge_report.json and natural_edge_evidence.json.
  This limits the local survival claim; the final policy has no universal
  safety claim. Counterexamples are retained for future budgeted work.
- Moving the second arrival one decision earlier (531) changes the comparison:
  incumbent fails, final policy passes. At 532 the original FIRE had already
  committed the jump. Predeclared branches at 531 scored -975 for continuous
  FIRE and +25 for delays of four or seven decisions; all three ranking pairs
  were correct. See precommit_decisions.json and precommit_edge_report.json.
  Both early and late recipes remain executable, illustrating the difference
  between a preventable decision and an already committed trajectory.
