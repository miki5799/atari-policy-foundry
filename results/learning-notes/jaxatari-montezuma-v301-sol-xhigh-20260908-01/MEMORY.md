# Montezuma public-learning memory

## Confirmed observations

- Reset seeds 0..7 all expose the same start chamber: Player `(77,26)`, Key
  `(13,52)`, Conveyor `(60,88,40x5)`, doors at `x=16/140`, centre ladder
  `(72,49,16x39)`, lower ladders at `x=16/128`, and a Skull at `(94,120)`.
  Evidence: `seed_check.py`, 35 DOWN decisions per seed, 1,120 native frames.
- DOWN from the start descends the centre ladder to `(77,65)`, then commits to
  a leftward conveyor/dismount motion ending at `(54,68)`. At `(54,68)`, every
  action 0..17 was tested for 12 decisions. Cardinal/diagonal movement had no
  positional effect; every FIRE variant only produced a vertical jump with
  `x=54`. Evidence: `actionscan.py` runs recorded in the learner transcript.
- The `(54,68)` state is observationally absorbing for ordinary controls:
  20,000 seeded random actions caused no position, room, score, inventory,
  life, or termination change (vertical jump phases were excluded from the
  positional event counter). Total return remained 0. Evidence:
  `random_stream.py` (`start (54,68)`, `end (54,68)`, 0 reward).
- This was not explained by one sticky-action continuation. From public
  checkpoints near the conveyor edge and ladder foot, 600 and then 1,800
  pattern/sticky-seed branches produced no reward, life loss, inventory, or
  state below `y=68`. Evidence: `sticky_search.py`; outcomes and counts are in
  the learner transcript.
- A separate targeted test ran 300 independent development-seed resets, each
  with 10 DOWN decisions followed by 80 random decisions (24,000 randomized
  boundary decisions). None reached `y>68`, changed rooms, collected the key,
  changed score/lives, or terminated. Evidence: `transition_random.py`.
- The final validation exposed partial transition observations `(77,66)` and
  `(77,67)`. An all-action scan from `(77,66)` found that UP variants return to
  the top, DOWN variants enter the same conveyor ride, cardinal/FIRE variants
  remain fixed, and DOWNFIRE variants merely slow the left drift while jumping.
  No action reached `y>68` or changed score/lives. Evidence: `boundary_scan.py`.

## Rejected hypotheses

- Repeated or diagonal movement can walk off the conveyor at its left stop:
  rejected by the all-action scan and 20,000-action random trace.
- Jumping before the stop, alternating direction/FIRE, or changing the future
  sticky stream permits a lower-floor transition: not observed in the sticky
  pattern trials or 300 independent randomized boundary trials.
- The visible key can be collected directly from the upper-left floor: at the
  door stop `(20,26)`, DOWN, UP, all relevant FIRE/LEFT combinations, and long
  holds produced neither movement through the door nor reward.
- The visible rope at `x=111` can be entered from the upper floor: tests aligned
  at `(108,26)` with DOWN and FIRE/directional combinations only jumped on or
  walked along the upper floor.

## Capability and return status

- Best observed development return: **0**.
- Chambers reached: **1** (the initial chamber only).
- Items collected / doors opened / treasure chamber / later difficulty:
  **none observed**.
- Complete native episodes: **none reachable in experiments**. The accessible
  upper floor and conveyor stop contain no reachable hazard; long random runs
  neither lost a life nor terminated. Decision-guard truncation is therefore
  distinct from a completed episode.
- Standalone validation: `lab.py evaluate`, seeds 0..7, 500 decisions each.
  Every episode returned 0 and ended at the decision guard; histories are
  recorded in `final_eval.json`. End positions were on the ladder boundary for
  seeds 0..6 and the conveyor stop/jump for seed 7; no reward event occurred.

## Selected policy

`policy.py` is a public-observation feedback controller. It aligns with and
descends the centre ladder using DOWNFIRE, cycles the plausible jump-off inputs
at the ladder/conveyor boundary, and has a generic item/ladder fallback if a
final sticky continuation reaches a new chamber. This preserves the only
plausible progress attempt while avoiding an immediate unconditional conveyor
commitment.
