# Search portfolio and headroom

## Capability frontiers

| Frontier | Candidate | Evidence | Limitation / next test |
|---|---|---|---|
| Robust full-episode return | `policy.py`, SHA-256 `48db20cc40fd3379305d38f11f6612f2d408fd840bdf42a49312f47ffe00b3c6` | Exploration seeds 0–7: 475–775, mean 584.375 (`farmer_v5_all.json`). Model-validation mean 568.75 and promotion mean 606.25 with no post-freeze changes. | Rare rewarded jumps can still become collisions; resample those exact arrivals. |
| Progression / deepest phase | `climber_v6.py`, SHA-256 `099a27b2e9bc6467b65091d12cb724809ca16d46abd970de3be765b230c138cc` | Seed 0 reaches Player y=21 at the final ladder and scores 275 (`baseline_v6.json`; exact recheck `def1a5d184832828f2aff08be697d1f4:2210`). | Final transition freezes and kills Player without awarding the bonus; eight-seed mean is only 62.5. |
| Survival / natural continuation | Final `policy.py` | Exploration averages 4008.9 decisions; seed 2 is still active at the 5000-decision guard with return 550. All eight protected seeds score 450–675. | Most lives ultimately end at bonus timeout; no level reset or extra life is exploited. |
| Repeatable reward rate | Final `policy.py` | 4675 raw points across 32,071 exploration decisions: about 145.8 points/1000 decisions and 115 bomb crossings. Protected folds add 4700 over 29,410 decisions. | Magic-bomb arrival rate is uncontrolled; two rare normal crossings were lethal. |
| Perturbation robustness | Final `policy.py` | The direction-priming controller more than doubles the unprimed farmer's exploration mean (584.375 vs 281.25), runs under native 0.25 sticky actions, and generalizes to eight unseen protected seeds. | No explicit sticky-resampling suite was run at its rare lethal crossing states. |
| Held-out predictive accuracy | `model_tests.py`, SHA-256 `54c50913b51556198beafb3b4aca78f6b9331d73eab4fbbdf391249483de2c7e` | Six preregistered exact/resampled ladder reports: every reward/presence/floor/termination target correct, endpoint y error 0, max one-step y error 2 within tolerance. | Tests cover two ladder types, not jump survival or the final top transition. |

The earlier unprimed rate candidate is retained as `farmer.py`, SHA-256
`f1f01a158590f9d5aa0f687df253513d33b82af2dc774ea1ee20b8c4d234a76e`;
its eight-seed mean is 281.25 and it is dominated by the final farmer, but its
histories document the failure that motivated direction priming.

## Headroom audit

- Current raw-return decomposition: on exploration the final candidate earns
  2425 from normal-bomb crossings (95 +25 rows and one +50 row) and 2250 from
  18 magic-bomb crossings, for 4675 total. It receives no top-of-building bonus.
- Largest reachable but underused reward source: the visible completion bonus is
  up to 990 per life, potentially dwarfing several bomb crossings, but every
  tested final-ladder control sequence killed the Player without paying it.
- Plausible qualitatively new reward/progression mechanism: synchronize the final
  ascent with Kong's phase, complete the rescue, then determine whether the game
  loops to another reward-bearing level.
- Extra-life, timer, level-loop or repeatability effects: three starting lives
  reliably create three farming windows. Bonus zero kills a life. No extra life,
  successful level loop, score rollover, or terminal completion was observed.
- What presently prevents 2x, 5x and 10x return: 2x is mainly limited by timer
  deaths, uncontrolled magic frequency, and rare sticky-action collisions. A
  reliable 990-point completion could exceed 2x. Repeated completions or an
  extra-life mechanic would be needed for 5x–10x.
- Cheapest experiment that could change the answer: clone the two public lethal
  crossing arrivals and test 8–16 sticky continuations at several preregistered
  FIRE offsets (about 25,600 native frames). This could remove the remaining
  collision loss without reopening the much harder top-transition problem.
