# Persistent experiment memory

## Current promoted artifact

- Parent: `policies/temporal_baseline.py`.
- Promoted direct repair: `policies/diagnostic_repair.py` (clone-free, five
  declared exceptions). It reserves oxygen at 22 with cargo, forces ascent at
  six divers, and screens pursuit with short threat-handling windows.
- Distilled comparison: `policies/distilled.py` (clone-free, 247-leaf tree).
- Hypothesis: short-horizon counterfactuals improve combat/survival, while the
  repeated missed-delivery counterexample requires an explicit long-horizon
  goal-conversion repair.
- Predicted change: more deliveries and lower catastrophe for direct repair;
  higher local score but weaker delivery behavior for pure distillation.

## Commands and seeds

- Tests: `.venv/bin/python -m pytest -q seaquest_experiment/tests` (8 passed).
- Search: seeds 10--19; snapshot, temporal, teacher, repair, distilled.
- DAgger: round 0 seeds 10--14 from temporal-student states; round 1 seeds
  15--19 from evolving tree-student states; planner horizon 7; 7,096 labels;
  classifier seed 2468.
- Held out: complete untouched panel 100--119 for all four clone-free policies
  and the separately reported clone teacher.
- Reproduce promoted policy: `.venv/bin/python -m seaquest_experiment.evaluate
  --policy policies/diagnostic_repair.py --seeds
  100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119
  --seed-role held_out --output out/recheck.json`.

## Headline result (held-out return)

- Snapshot baseline: median 110, IQM 104, q10 80, catastrophe 0.95, 1 delivery.
- Temporal parent: median 120, IQM 130, q10 100, catastrophe 0.90, 2 deliveries.
- Clone teacher: median 460, IQM 450, q10 338, catastrophe 0.85, 3 deliveries;
  not artifact eligible.
- Diagnostic repair: median 240, IQM 643, q10 140, catastrophe 0.60,
  8 deliveries. IQM teacher loss -193; retained fraction 1.603.
- Distilled tree: median 260, IQM 256, q10 218, catastrophe 1.00,
  0 deliveries. IQM teacher loss 194; retained fraction 0.394.
- All 20 episodes in every held-out regime terminated naturally. Full rows and
  regime labels are in `out/final_report.json`.

## Important failures and counterexamples

- Temporal baseline repeatedly collected 7--10 divers over a life sequence but
  failed to convert them; 9/10 search episodes had zero delivery.
- Initial clone teacher improved kills/local survival but delivered zero groups
  on search seeds, falsifying teacher execution as a replacement for the outer
  loop. Its short horizon underweights goal conversion.
- Pure imitation inherited that weakness: held-out score improved, but only 60
  pickups and no deliveries. More agreement alone is not the next repair.
- The DAgger run exported the valid tree, then failed only while serializing a
  NumPy integer in run metadata. Serialization was fixed; the expensive labels
  were not rerun. Essential provenance is recorded in `out/final_report.json`.

## Next step

Replace the teacher's horizon-7 leaf heuristic with an event-aware option
planner (carry/diver/ascent phases), then relabel student-induced states near
oxygen thresholds and full-load transitions. Promote only if it reduces the
zero-delivery counterexample on same search seeds without losing the repair's
IQM; do not spend more rounds imitating the current teacher unchanged.
