# Development findings

Public experiments only, October 1, 2026. Development seeds are adaptive data.

Final selection: policy.py is byte-identical to candidate_COMBAT_WAIT_2.py.
Frozen evaluator hash: c3f7ac2c0a966aa6056bd1aa81a7189a2a628a6ba0916a8f702069f9a6407ac3.
Observed returns: 72,200 at 20,000 decisions on seed 0; 36,200 at 10,000 on
each of seeds 5, 11, 23; 178,400 at 50,000 on seed 17. All selected episodes
remain active at their guards. The complete long trace has 99 room changes,
no public life decrease, no below-screen entry, and reserve Lives=2 throughout.
Complete selected episode return and hidden-panel performance remain unknown.

- RIGHT and RIGHTFIRE have equal measured speed (~1.33 px/decision). Diagonal
  movement repeatedly hops ~16 px; fire does not increase speed.
- Horizontal actions cannot leave an engaged ladder. All late detours, pauses
  and retreat branches in the coconut case failed: ladder_probe.json.
- A 24-decision room-1 delay avoids its initial bad ladder arrival. Repeating
  that delay after resets raises v11's complete return to 8500 on seeds 0,1.
- Jump peaks do not establish arrival on a supporting platform. Landing checks
  raise matched complete return from 2100 to 4100. Screen 3 needs intermediate
  8 px steps; direct 16 px ascents can stall.
- Bell replenishment and upper-fruit values 200,400,800 are observed. Naive
  farming regresses complete return. Earlier high-shot ducking succeeds locally;
  all actions at the last-moment checkpoint lose the life. The initial facing
  explanation was falsified. The first low-shot timing prediction was also wrong;
  a later jump survived (low_probe.json).
- Height-matched flat combat beats hopping at the declared combat checkpoint.
  Restricting the trigger to the player's feet level avoids suppressing needed
  staircase hops. v16 reaches 12400 through native game over.
- A short grounded combat pause changes later arrivals. Wait=1 and 2 improve
  observed horizon returns; 3,5,6 regress. Wait=2 is selected, but eventual
  complete-episode ordering against wait=1 is unknown because both remain active.
- Selected regresses the old v9 room2-upper-monkey recipe versus v16: old passes,
  selected fails. At selected's own natural seed-5 arrival (step 680), both pass
  the same goal and handoff. Arrival phase is an alternative explanation; this
  is not evidence of a universally better attack response.
- All nine saved case setups reproduce. Several old/farming cases remain
  observed failures. No mismatch or unknown was counted as success.
- Broad matched checks, seeds 5 and 11, guard 10000: v16 ends at 12400 after
  4451 decisions; selected accumulates 36200 and stays active. Delta +23800 each;
  these are incomplete pairs, not completed-episode wins.
- Identical sampled-seed outcomes do not establish final-panel generalization.

Evidence: cases.json, repair_tests.py, regression_policy.jsonl,
natural_regression.jsonl, *_probe.json, physics_initial.json, selection.json,
validation_*.json and LEARNING_REPORT.md. Failed policies are retained separately.
