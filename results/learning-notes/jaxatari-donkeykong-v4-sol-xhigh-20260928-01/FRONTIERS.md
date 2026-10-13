# Search portfolio and headroom

Final candidate: `policy.py`, SHA-256
`cea7525694c49256652168b26906a3e9d1244a45a85b811af0a5beb07ecc9abf`.

## Capability frontiers

| Frontier | Candidate | Evidence | Limitation / next test |
|---|---|---|---|
| Robust full-episode return | Final phase-aware state machine | Exact-policy model-validation 2 mean 25,825; two promotion folds combined mean 25,762.5; promotion-2 mean 27,825 | Promotion seed 19 returned 11,400 |
| Progression / deepest phase | Final late-board stationary-pass route | Exploration seed 0 returned 36,800 (`late_stationary_aligned_seed0.json`) after clearing the formerly fatal third-board row-2 encounter | Later row-2 and ladder arrivals still consume lives |
| Survival / natural continuation | Safe-zone precursor plus final late-board rule | Seven of eight promotion episodes returned 25,800–29,300 | One outlier lost lives to three distinct collisions |
| Repeatable reward rate | Alternating ramp/rivet serpent | Repeated 4,100 ramp and 3,500 rivet completion bonuses plus 100-point crossings and an 800-point hammer event | No extra-life mechanism was identified |
| Perturbation robustness | First-barrel jump | Three resampled sticky continuations, horizons 1/9, all discrete targets exact and y error 1 pixel | Prediction test covers one encounter class |
| Held-out predictive accuracy | MODEL M2 and full-episode phase model | Model-validation seeds 12–15 and promotion seeds 16–23 were never construction seeds | Full-episode returns retain high tail risk |

## Headroom audit

- Current raw-return decomposition: each ramp completion contributes about
  4,100 plus several 100-point barrel jumps; each rivet completion contributes
  about 3,500 plus eight 100-point rivets and often an 800-point hammer hit.
  Repeating the pair, rather than farming a single event, dominates return.
- Largest reachable but underused reward source: additional complete
  ramp/rivet cycles. The final controller demonstrates 36,800 on exploration
  seed 0, while held-out medians remain near 27,000.
- Plausible qualitatively new reward/progression mechanism: surviving enough
  late cycles to discover higher-difficulty layouts or an extra-life threshold.
  Neither was identified from public HUD histories.
- Extra-life, timer, level-loop or repeatability effects: screen pairs repeat;
  Lives only decreased in observed histories. Waiting too long can expose the
  player to hazards or timer loss, so deliberate reward farming was dominated.
- What presently prevents 2x, 5x and 10x return: one or two sticky-sensitive
  fireball/gap encounters per late rivet board, occasional upper-ramp ladder
  collisions, and no observed life replenishment. Promotion seed 19 shows the
  lower tail can still end after roughly one cycle.
- Cheapest experiment that could change the answer: clone 8–12 natural
  third-board row-2 arrivals and compare vertical jump lengths / ladder entry
  phases (estimated 3,000–6,000 native frames). A full controller change would
  still require roughly 50,000–70,000 frames of multi-seed validation, more than
  the remaining budget supports, and all protected folds are consumed.
