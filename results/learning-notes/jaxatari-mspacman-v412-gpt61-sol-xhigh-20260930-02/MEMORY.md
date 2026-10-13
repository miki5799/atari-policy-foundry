# Development findings

- Public walls support a navigation graph of corridor centers by inflating each
  rectangle by six pixels. Pellets inside wall regions are not navigation goals.
  Maze completion has been observed; repeated pellet resets can share a wall layout.
- Four native frames usually move the player four pixels. A requested turn is
  buffered while the previous movement continues. Early turn requests remove
  junction oscillation. They must account for the current movement direction:
  a perpendicular request cannot perform the desired reversal first.
- Ghosts normally move four pixels per decision; frightened ghosts move two.
  A directed flood from their observed movement is much more useful than only
  their current undirected distance. Evade-v4 beat turn-v3 on all six initial
  complete episode pairs, including multiple maze completions.
- Blue ghosts are valuable targets. Hunt-v5 prioritizes captures; motion-v6 adds
  the movement-aware turn fix. On eight same-seed, 6000-decision complete pairs,
  v6 gained on five and lost on three against v4. Both sources are retained.
- White/blue warning flashes persist across observations. Two observed warning
  periods ended 14 and 17 decisions after the first white observation. A model
  predicting UP would die and LEFT/DOWN would survive at the seed-5 expiry case
  correctly ranked LEFT over UP but wrongly predicted DOWN safe: the wall graph
  has no downward exit at that corner. Saved predictions and results preserve it.
- Cases and test versions are executable in cases.json / repair_tests.py.
  The two head-on cases favor v4 over v3 in 60-decision survival contracts.
  Some junction contracts used overly specific positional goals and returned
  unknown; these are not passes. The corrected action-ranking turn probe passed.

All results are adaptive development evidence. No hidden final seeds were used.

## Selected mechanism and additional contrasts

- The normal-ghost choice dataset includes both turns and straight junction
  exits. 1086 choices from seeds 0/1 trained four small softmax models; 958 choices
  from seeds 2/3 gave 662 correct top choices (69.1%), versus 449.8 expected under
  uniform choices. These are adaptive history data. The older turn-only files
  were biased by conditioning on a turn; their accuracy is not used.
- Forecast-v12 propagates a distribution of normal ghost positions for six
  decisions, retaining non-reversal and current public wall geometry. Its risk
  field supplements a reduced geometric-distance penalty. The action-ranking
  probe chose RIGHT, which survived; UP and DOWN died. Predicted ordering of
  the two fatal alternatives was wrong, but observed choice regret was zero.
- Forecast-v12 beat hunter-v9 on 14 of 16 full same-seed episodes. Mean returns
  were 16003.75 versus 10765. Seeds 0..11 used guard 6000 and seeds 12..15 guard
  10000, equal within each pair; all reached game over. Seeds 1 and 9 regressed.
- Increasing the safety distance, checking all possible corridor exits, broad
  warning memory, improved corner heading memory and fruit weighting did not
  improve their matched complete-episode panels. They were not promoted.
- Late warning memory gained 645 points/episode on the first four seeds, then
  lost on its broader panel, including a large seed-8 loss. Forecast-v12 stayed.
- Power preservation tied forecast-v12 on seeds 0,1,2,3,9. A direct branch test
  favored detouring: its resource-valued utility was 220 versus -240 for an
  immediate refresh. The 300-point power resource value is a learner assumption,
  not native return; no observed whole-episode benefit justified promotion.
- Active tests are frozen in repair_tests_v3.py. Versions 1/2 and their old
  recipes are retained; their overly specific spatial contracts yielded unknown,
  not pass. The active progress contracts use native reward and an explicit
  failure deadline instead. Late, already-trapped cases can fail both controllers.

The final entry is the frozen forecast-v12 source. Its source SHA-256 is
7f4bab2e90079022ac5476c63d09be6192a269f052750e9fc6dd42f78e01e95c.
