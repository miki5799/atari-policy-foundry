# Figures

Draft figures for [SKELETON.md](../SKELETON.md); claim IDs refer to
[EVIDENCE.md](../EVIDENCE.md). All runs are exploratory. The figures show the first
learner of each cell; the replicates of six GPT-6.1-sol cells are in C1, C2 and C8.
Figures are numbered in the order the skeleton cites them.

```sh
.venv/bin/python manuscript/figures/make_figures.py extract   # run store + records -> data.json
.venv/bin/python manuscript/figures/make_figures.py           # data.json -> *.pdf, *.png
.venv/bin/python manuscript/figures/make_figures.py seaquest  # only figures whose name matches
```

`extract` reads the main checkout's `.runs/` (held-out `result.json` files, candidate files,
learner transcripts) and the committed records P0, P1, L0, the phase ablation and the
matched-protocol baselines under `research/jaxatari/`. Plotting reads only the committed
`data.json`, which holds derived numbers, run IDs and hashes, not paths.

**Conventions.**
- For single episodes (Figures 3, 7b–c, 8b), a filled marker ended in game over and an open
  one stopped at a limit: a training test's decision limit, or a frame cap. For means
  (Figures 2a, 7a, 8a), an open marker is an evaluation in which some episodes stopped at a
  policy response timeout before 108k frames; the mean is over the others. In Figure 5, a
  dot crossed the first laser gate and a cross died at it.
- A black bar is a mean. A thin grey line joins the cells of one start.
- Returns that span orders of magnitude are on logarithmic axes, symmetric-logarithmic
  (linear below 100) where zeros or negative returns occur.
- Categorical colours follow one fixed order: blue, orange, aqua, yellow. Ordinal steps use
  one blue ramp. Both pass the dataviz palette validator for light mode, adjacent pairs
  for lanes, all pairs for scatter panels. Blue marks the program as learned or
  GPT-6.1-sol, orange the frozen or ablated version or DeepSeek-v4.1-flash, as each
  legend says.

**Sources.**
- *Held-out evaluations*: 20 fresh starts, 108k-frame checkpoint (primary) within an
  800k-frame cap, sticky actions p = 0, `jaxtari-v1`. The historical Seaquest policies in
  Figure 7a learned and were evaluated on `jaxatari` 0.1.0 with a 108k cap.
- *P1 cells* (Figures 6, 7b–c, 8c): `research/jaxatari/evaluations/p1-mechanism-interventions-20261208/`.
  A researcher harness ran them, one process per game `Runtime`, on diagnostic seeds
  outside the run registry, not `tools/evaluate.py`. Their base returns therefore differ
  from the held-out records. The derived policies that RESULTS.json names are not
  committed; the edits are described in the P1 README.
- *Phase ablation* (Figure 5): `research/jaxatari/evaluations/montezuma-phase-ablation-20261208/`,
  a researcher harness on `jaxtari-v1`, sticky p = 0.
- *Matched-protocol cells* (Figure 8c): `research/jaxatari/analyses/matched-protocol-baselines-20261208/`,
  20 diagnostic starts per cell, 108k cap.

## Figure 1. Method

![Method](method.png)

**a, Learning.** A language model writes `policy.py` and revises it between tests. The
conditions differ in what the learner may use: L0 replies once without tools, L1 revises
after host-run tests, D also plays the game through a shell with checkpoints. A–C, not
drawn, are the other cells of a 2 × 2 with D: native tools (A), a shell (B), native tools
and the game (C). **b,
Evaluation.** The frozen program plays fresh held-out starts with no model and no tools
in the loop; it may still update its own state during play. **c, Diagnosis.** Because the
program is readable code, the game and the program can be changed separately. Every cell
of the 2 × 2 runs on the same starts, and the interaction (R₂ − R₄) − (R₁ − R₃) measures
what the mechanism contributes under the change.

## Figure 2. Zero-shot programs: algorithms without grounding (R0; C1)

![Zero-shot](zeroshot.png)

**a.** Every evaluated L0 policy of the two models, one per distinct policy hash (17
GPT-6.1-sol, 47 DeepSeek-v4.1-flash), held-out mean at 108k frames; games sorted by the
GPT-6.1-sol score. Open: the Phoenix evaluation is incomplete (18 of 20 episodes reach
108k; mean over those). Cross: King Kong DeepSeek s2, whose 20 episodes all stopped with
a policy error after about 580 frames. GPT-6.1-sol's Asterix program reaches the 800k cap
(4.87M). **b.** 24 of these
programs from eight games, read against the L0 analysis's rubric by Sonnet 5.5 readers
and spot-checked. The adaptation level is the highest one found; the rubric's "online
learning" is shown as outcome-triggered change. The readers saw each policy's evaluation,
so the coding is not blind to return. GPT-6.1-sol's programs for Donkey Kong, King Kong
and Montezuma's Revenge each contain six to eight of the nine mechanisms and score 0.
## Figure 3. Anatomy of two discovery runs (R1; C2, C3)

![Anatomy](anatomy.png)

Frostbite D (`apf6-frostbite-d-20261207-a01`; 97 tool calls, 26 tests, 20 candidates)
and Donkey Kong D (`apf6-donkeykong-d-20261207-a01`; 109 calls, 34 tests, 28
candidates), both GPT-6.1-sol. The x-axis counts the learner's tool calls.

- **Top.** One mark per training-test episode, from the test records in the transcript.
  Tests differ in length: an open triangle stopped at the test's decision limit, so its
  return is a lower bound. Only like-for-like changes are annotated as gains. The door
  fix is one: candidate 2 → 4 changes only the door's x, in three constants
  (`x<122` → `x<128`, `x>126` → `x>130`, `tx=124` → `tx=129`); seed 0 goes from 160
  (game over after 904 decisions) to 5,560 (game over), seed 1 reaches 3,420. The
  `airmaxv` and `rivet()` annotations mark when a mechanism first appears, not a measured
  gain: tests around them differ in length.
- **Middle.** Activity, by rules on each tool call; a call can sit in several lanes and
  calls that match none are not drawn.
  - *plays the game*: a game tool (`game_open`, `game_reset`, `game_step`,
    `game_rollout`, `game_clone`, `game_restore`), or a shell command matching
    `request(`, `from environment import`, `explore.py` or `probe.py`;
  - *reads trajectories*: `read_history`, or `history_rows`, `inspect_run`,
    `deaths.py`, `samples.py`, `import reports`;
  - *edits policy.py*: `write_policy`, `edit_policy`, or a shell command that writes
    `policy.py` (redirection, `p = 'policy.py'`, `cp … policy.py`, `sed -i … policy.py`);
  - *runs a test*: `test_policy` or `lab.py test`.
- **Bottom.** Lines of each candidate, at its first test.

## Figure 4. Code strata (R1, R2; C3, C4)

![Strata](strata.png)

Each candidate's lines, coloured by the candidate that introduced them. Candidates are
ordered by file modification time; each is aligned with its predecessor
(`difflib.SequenceMatcher`, whitespace removed, so re-indented lines keep their origin).
Blank lines count, so a column's height is the file's line count. Dark strata are old.
Annotations mark where a mechanism's lines enter and how much of candidate 1 survives.
Reference: the same model's L0 programs for the same game, each larger than the final
feedback program (Frostbite 682 lines, Donkey Kong 954, Montezuma's Revenge 709
and 1,045). For Asterix the reference is DeepSeek-v4.1-flash L0 (8 programs, 341–493
lines); GPT-6.1-sol's L0 Asterix program (550 lines) is the cross-model comparison in C3.
Strata and annotations come from the candidate files alone, for Montezuma's Revenge
too, whose transcript reading in C2 is an agent's summary.

## Figure 5. The laser clock: one measured fact, removed (R1; C2, C11)

![Laser clock](laserclock.png)

Montezuma's Revenge D, GPT-6.1-sol (`apf6-montezumarevenge-d-20261207-a01`,
`83469650ffdc`), from the phase-ablation record. The game's laser beams run on a hidden
128-frame cycle that the observation does not show, and start-up NOOPs shift where an
episode begins on it. The program as learned measures the shift from the skull's position
at its first decision (L17–18); the ablated version fixes it at 20, the line's own value
for a skull at x = 85. Nothing else changes. **a.** One laser period: each start-up delay
0, 4, …, 124 frames, 24k frames each (n = 32). As learned (outer ring), the program
crosses the first laser gate from every delay; with the offset fixed (inner ring), only
from 16, 20, 24 and 28. The arc marks 14–30 frames, where the fixed offset works in the
one-frame sweep of **b**. The shaded sector is the start range of the evaluation, 0–30
NOOP frames. **b.** That range in one-frame steps (n = 31, 24k frames): fixed at 20, the
program dies at the first gate on 14 of 31 delays and earns 500–600 points; otherwise it
scores like the original. **c.** The run's 20 held-out starts at 108k frames: 188,700 →
139,985. The five lost starts have delays of 1, 3, 7, 12 and 12 frames; the other fifteen
score 177,900–196,300 against 176,900–198,300. **d.** The two lines. 4·(90 − sk)
recovers the delay to within 3 frames, modulo 128, on every start, and the program waits
for phase 64 before every laser sprint. The mechanism (beams lethal for 92 of every 128
frames) is the record's reading of the JAXtari source.

## Figure 6. How a runtime estimate enters the decision (R3; C6, C10)

![Estimates](estimates.png)

P1 interventions. **a–c, Enduro B**, DeepSeek-v4.1-flash
(`apf6t-enduro-b-20261204-a01`, `0d3d6cea18f2`): 20 paired starts per cell, 800k-frame
cap. Snow (`SnowWeatherMod`) divides steering speed by 2.0. Three versions of the
program: as learned (steering and drift estimated during play), frozen at the dry-road
calibration (steer 5.15, drift 0.09, from five separate calibration starts), and frozen
at the initial guess (2.0, 0.5). (b) The estimate tracks snow: per-episode means
5.06–5.25 on the original game, 2.72–2.86 under snow; its minimum within an episode
is 0.8–1.4 in both worlds. (c) The estimate divides the lane-change cost, so a lower
estimate makes every dodge look costlier. This loss mechanism is read from the code, not
isolated.

**d–f, Phoenix L0**, GPT-6.1-sol (`apf6-phoenix-l0-20261207-a01`, `502572c63651`): 20 paired
starts per cell (a four-start pilot, then 16 confirmation starts), 24k-frame cap.
`fast_player` doubles the player's step (8 px per decision instead of 4). The frozen
version removes L581–582, so the speed stays at its initial 4.0, which is also the
original game's speed. (d) Under the change, adaptive scores 75,577 against 55,475 and
reaches the cap on 15 of 20 starts against 7; the interaction is +20,274, positive on 19
of 20 starts (exact sign-flip test, p < 0.001). (e) The one-step prediction error of the
player's position that the P1 harness logs: 0.71 against 1.79 px under the change; in
the original game the frozen value is exact and predicts slightly better (0.24 against
0.34 px). (f) Here the estimate is the step of the planner's motion model.

The same kind of mechanism, online system identification, lowers the return in one
program and raises it in the other: interaction −464 in Enduro B (negative on 14 of 20
starts, p = 0.012) and +20,274 in Phoenix L0. The reading that this depends on how the
estimate enters the decision rests on two programs from different models and
conditions.

## Figure 7. Same competence, different rules: Seaquest (R4; C7)

![Seaquest](seaquest.png)

**a.** Ten historical Seaquest policies (P0 §1): held-out evaluations in the original
game and with unlimited oxygen, 108k-frame cap, `jaxatari` 0.1.0. Points
are means, lines interquartile ranges. In the open marker's base evaluation one of 20
episodes stopped at a policy response timeout; its mean is over the other 19.
Removing the oxygen limit should not hurt a policy that encodes the rule "surface when
oxygen runs low". One policy (`s1-b1-seaquest-free-20261116-a02`, `ee5d66ed6b4c`)
collapses: it leaves the surface only when oxygen rises, which never happens once oxygen
is pinned. Another (`custom-s2-b1-seaquest-tests-20261118-a03`, `0b1224d9035e`) tests
depth alone and doubles its return. **b.** The P1 2 × 2 on the simulator the policy
learned on, 20 paired starts, 108k cap: patching line 30 leaves every original-game
return identical (20/20) and removes the collapse, 1,787 → 266,892, 50 % above the base
of 177,642. The share of decisions spent returning to the surface falls from 98.5 % to
2.9 %. **c.** Replication on `jaxtari-v1`, where the same policy scores only 14,340 in the
original game: 1,896 → 125,373; 98.0 % → 0.9 %. The patch is the researcher's: it shows
that the cause can be diagnosed in code, not a capability of the learner.

## Figure 8. Competence and its protocol (R5; C8, C9)

![Competence](competence.png)

**a.** GPT-6.1-sol, the first learner of each cell: held-out means at 108k frames
(replicates in C8). The Seaquest L1
evaluation has no result yet; Venture has no L1 run, and its D evaluation is incomplete
(16 of 20 episodes reached 108k; the open marker is their mean). **b.** Return against
frames played for the 20 held-out episodes of four D policies. Lines join the measured
points at 0, 108k frames and the episode's end, so they show average rates, not the path
in between. Donkey Kong D, Montezuma's Revenge D and Kangaroo D score as fast after 108k
frames as before (ratio of mean rates 1.01, 0.94 and 1.00), so their score is set by the
frame cap; Donkey Kong's episodes end in round 125, where the simulator breaks down
(C3). Frostbite D's end in game over, 17 of 20 before 108k frames. **c.** Sticky actions
at the ALE standard p = 0.25, 20 new starts per policy, 108k cap; each dot is one
episode as a percentage of that policy's held-out mean at p = 0, which ran on other
starts through `tools/evaluate.py`. Diamonds: the mean at p = 0.05, run only for Donkey
Kong D and Montezuma's Revenge D. Seaquest A is `apf-ab-seaquest-a-20261127-a01`; the
DeepSeek-v4.1-flash policies are Breakout B and Asterix D. The three policies that cycle
through their screens keep the least. The replicates of Donkey Kong D and Montezuma's
Revenge D do not cycle (C8). **d.** Effective sample size of the held-out
score: the 20 starts grouped by identical 108k return. JAXtari's Donkey Kong ignores the
start's random key, and Montezuma's Revenge and Kangaroo vary their starts only by NOOPs
(GC).
