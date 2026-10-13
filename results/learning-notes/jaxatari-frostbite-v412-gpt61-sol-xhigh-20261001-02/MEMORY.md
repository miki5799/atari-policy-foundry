Observed public mechanics and current evidence (2026-10-01):

- A vertical jump lasts eight decisions (32 native frames). Resting player y:
  shore 56; rows 84, 109, 134, 159. Airborne sprite y is not a row label.
- White-row landings add one IglooProgress and 10 * current level points.
  The whole row changes color. Completing all rows replenishes white ice.
  IglooProgress 16 permits entry. Progress survives a lost life.
- Entry on the shore requires UP in a narrow x range. A matched level-one
  experiment measured reward 570 at x=120,122,124, and zero at 110,114,118,128.
  Do not substitute broad sprite/door overlap for this observed range.
- Hazards and missing ice can start a delayed loss of control before Lives
  decreases. A bear can also leave the player at x=7,y=54 indefinitely; seven
  action branches of 48 decisions each did not recover it. Prevention matters.
- Motion is estimated from public object matches. Ice can split into multiple
  segments with different speeds; a single row velocity is an approximation.
- Baseline v1 full episodes (seeds 0,1; guard 10,000): 12620,6200, both game_over.
- v2 passed two saved reward-plus-survival repair cases but scored 5550,6890
  on the same full episodes. It was not promoted. Local improvement was insufficient.
- v3 (two-jump lookahead, dense landing points, repositioning) reached 7870,8580
  with lives remaining but both episodes hit guard 10,000 after bear stalls.
- A 40-decision directional ranking prediction at the first goose encounter
  was wrong: UP survived; the left/right first-jump alternatives failed on later
  landings. First-landing safety does not establish the safety of a full route.
- Moving UP immediately at x=120 with an approaching bear did not rescue an
  already compromised shore arrival. Door timing alone does not repair this.
- v4 entered too early (x>=116) and never entered successfully: both scores 160.
  Retained as a negative result; v5 combines the measured door range, rightward
  preparation on ice, and explicit predicted bear clearance.

Artifacts: repair_cases.json + repair_tests.py are executable versioned cases;
case_work.py uses repair.run_cases and repair.test_decisions. Model ranking reports
are decision_test_v1.json, door_mapping.json, door_probe.json, stall_probe.json.
The exact public prefixes in JSON recipes are reproducible, not independent data.

Final selection:
- policy.py is byte-identical to v6.py, SHA-256
  a9261aeb34698e14b45450b1f2ef5e51165bed1a90a2f4d1f49f9d97baf86fb2.
- FIRE after completion was measured to reverse the current row without losing
  progress. One press plus NOOP and held FIRE both reversed once; releasing and
  pressing again reversed twice. This enabled safe doorway preparation on ice.
- v6 at guard 20,000: seeds 0/1 = 129270/154890. Both eventually entered the
  unrecoverable bear state and remained natively unterminated. These are censored
  scores, not completed-episode wins. Baseline under the identical guard still
  terminated at 12620/6200. Instrument comparison correctly marks pairs incomplete.
- v6 broader guard 3,000 seeds 2/3/4/5 = 32180/29830/26690/33450, all censored.
- v8 (larger bear movement limit, wider clearance, diagonal shore approach) passed
  both late bear cases, preserving both early cases. Whole runs deteriorated:
  guard 20,000 seeds 0/1 = 80660/108570, both bear stalls; broader seed 4 naturally
  terminated at 17150 before the guard. Not promoted despite local improvements.
- v9 isolated the movement-limit change. It passed the saved late seed-0 entry
  case, preserved early cases, and tied v6 on broader seeds 2/3. Its long seed-0
  score fell to 124670, so v6 remains the incumbent.
- The late-case action ranking predicted entering now worse than reversing,
  waiting and entering. Observed utility -2000 vs 0: order correct, no observed
  regret among tested alternatives, but the predicted positive reward magnitude
  for the open-loop wait sequence was wrong. The adaptive v9 case did earn 4410.
- Final isolated policy.py evaluation on seed 6: 4980 at guard 1,000. Source hash
  equals v6's tested hash. Final budget: 998587/1000000 native frames charged.

Alternative explanations still open: bear reversal/chasing during entry, changes
  in collision vulnerability during the entry animation, and inaccurate forecasts
  of individual split floes. Improved per-segment tracking or entry-phase memory
  would require new charged continuations and whole-policy comparisons. The 1413
  remaining frames cannot support these validations; keep the measured incumbent.
