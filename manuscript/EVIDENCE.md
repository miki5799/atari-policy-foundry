# Evidence ledger

This file holds one entry per claim in [SKELETON.md](SKELETON.md).

**Types**
- *Observation*: measured, with nothing manipulated.
- *Intervention*: the game or the program was changed, and the effect measured.
- *Interpretation*: an inference from observations.

**Status**
- *Established*: the committed records support it.
- *Preliminary*: measured, but no committed record holds it yet.
- *Pilot*: committed, but below the planned sample size.
- *Hypothesis*: not yet tested.
- *Pending*: the experiment is not finished.

**Sources**
- *Run IDs* are under `.runs/<game>/`, with the held-out evaluation at
  `<run>-eval/private/result.json`.
- *Hashes* are the first 12 hex digits of the frozen `policy.py`'s SHA-256.
- *Scores* are means over 20 held-out starts with an 800k-frame cap, unless
  marked as scores at the 108k checkpoint. The historical Seaquest evaluations
  in C7 used a 108k-frame cap.
- *Analyses* are under `research/jaxatari/analyses/`:
  - *P0*: `p0-mechanism-verification-20261208`
  - *L0*: `l0-policy-mechanisms-20261208`
  - *GC*: `game-challenges-20261208`
  - *Baselines*: `matched-protocol-baselines-20261208`
  - *Replications*: `independent-discovery-replications-20261209` (commit
    `e418a996`). Independent GPT-6.1-sol learners on the same recipe as an
    earlier cell (same recipe hash), with no access to earlier policies,
    transcripts or analyses. The feedback replicates and Phoenix L0 rep2 were
    evaluated like the originals; Asterix L0 rep2 only to 108k frames, and the
    L0 rep3–4 programs not at all. Its scores, ends
    of episodes and cited code lines enter here; its explanations of the
    differences (search per frame, a taxonomy of games) are readings of n ≤ 3
    and do not.

**Intervention cells (P1).** The record is
`research/jaxatari/evaluations/p1-mechanism-interventions-20261208/` (README and
RESULTS.json). A researcher harness outside `tools/evaluate.py` ran the cells, one
game `Runtime` per process, on diagnostic seeds outside the run registry:
200000101–105 (Enduro calibration), 200001001–020 (Enduro), 200002001–020
(Seaquest), 200003001–020 (sticky actions), 200004001–020 (Phoenix: a four-start
pilot, then 16 confirmation starts). Its base returns therefore differ from the
held-out records. Each intervention is on one policy. RESULTS.json names the
derived policies by paths in another session's scratch space; they are not
committed, and the README describes each edit.

**Phase ablation (C11).** The record is
`research/jaxatari/evaluations/montezuma-phase-ablation-20261208/` (README, two
JSON result files, `run_ablation.py`). It ran outside `tools/evaluate.py`, one
`Runtime` per process, on `jaxtari-v1` with sticky p = 0: two sweeps of the
start-up delay, and the run's own 20 held-out seeds (100010296–315), used
diagnostically. `run_ablation.py` makes the ablated version by setting the offset
on the loaded policy, so no derived file is needed.

**Matched-protocol cells (C8, C9).** The Baselines record holds 12 cells of 20
starts on diagnostic seeds 200005001–020 (`jaxtari-v1`, NOOP starts): sticky
p = 0.25 at a 108k-frame cap for six policies, and p = 0 at a 20k-frame cap for
six. Its published numbers come from the reference-score records under
`research/reference-scores/`. ESBM's are from arXiv:2606.07127 v1: Table 2 for
Seaquest, King Kong and Kangaroo; appendix Table S9, without a stated seed count,
for Frostbite, Breakout and Asterix.

**Figures.** [figures/FIGURES.md](figures/FIGURES.md) shows the claims as
Figures 1–8.

## C1 Zero-shot programs contain algorithms but score from 0 to the cap

- **Type.** Observation; the explanation is an interpretation.
- **Status.**
  - The scores are established.
  - The explanation (where the needed unknowns can be observed) is a hypothesis.
- **Evidence.** GPT-6.1-sol, L0, one policy per game:

  | Game | Run | Policy | Score | Notes |
  |---|---|---|---:|---|
  | Donkey Kong | `apf6-donkeykong-l0-20261205-a01` | `067fa93d897e`, 954 LOC | 0 | |
  | King Kong | `apf6-kingkong-l0-20261205-a01` | `201ac4458e0b`, 848 LOC | 0 | |
  | Montezuma's Revenge | `apf6-montezumarevenge-l0-20261205-a01` | `8f1b8ce09199`, 709 LOC | 0 | game over at 706–886 frames |
  | Asterix | `apf6-asterix-l0-20261205-a01` | `e79b7c6909a8`, 550 LOC | 4,869,595 | cap; discrete-lane mode at L232–253 (P0 §2.3) |
  | Phoenix | `apf6-phoenix-l0-20261207-a01` | `502572c63651`, 655 LOC | 584,398.75 over 16 of 20 | incomplete; 368,879 at 108k over the 18 that reach it |
  | Ms. Pac-Man | `apf6-mspacman-l0-20261205-a01` | `f8e503379735` | 1,236.5 | DeepSeek L0: 2,004 |

  - Phoenix: 4 of 20 episodes stopped at policy response timeouts after
    360k–496k points; the scoring reports no primary mean. The earlier figure of
    552,723 averaged their prefixes in.
  - The 17 GPT-6.1-sol L0 policies are 429–1,045 lines long, median 722.
  - 24 policies from eight games were read against the rubric (L0 analysis).
  - A static scan of all 64 L0 policies (17 GPT-6.1-sol, 47 DeepSeek) found an
    online parameter estimate in 9 of 17 against 15 of 47. These are pattern
    detections, not mechanisms (PR #87 review); P0 supersedes the scan. It
    predates the replicates below.
  - Replicates (Replications §1, §5), three more GPT-6.1-sol L0 programs each in
    Asterix and Phoenix:

    | Game | Run | Policy | 108k | 800k |
    |---|---|---|---:|---:|
    | Asterix | `apf6-asterix-l0-20261209-rep2-a01` | `cfdf7039a4f7`, 546 LOC | 516,640 | stopped after 6.5 h, 5 episodes timed out |
    | Asterix | `…-rep3-a01`, `…-rep4-a01` | `8e3821ef4037`, `e6e5437c166e` | not evaluated | |
    | Phoenix | `apf6-phoenix-l0-20261209-rep2-a01` | `ef4fe146599f`, 589 LOC | 239,706 | 245,493, 20/20 game over |
    | Phoenix | `…-rep3-a01`, `…-rep4-a01` | `94df03ae0074`, `7190e4cfc98b` | not evaluated | |

    Read as code, all four programs per game estimate the player's motion
    during play (Asterix: player kinematics and lane velocities; Phoenix:
    `self.speed` and others). Phoenix rep2's estimate is the median of observed
    steps, clamped to 2–16 (L521), where the original uses an exponential
    average (L581–582). The evaluations of rep3–4 were halted for their running
    time; their reservations remain.
- **Limitations.**
  - One GPT-6.1-sol sample per game, except Asterix and Phoenix (four programs,
    two evaluated).
  - Causes of the zero scores are read from code.
  - Ms. Pac-Man runs against the grounding explanation.
- **Would change it.** Replicates of a zero-scoring L0 cell (Donkey Kong or
  Montezuma's Revenge). Six DeepSeek Asterix replicates already show a spread of
  268–10,485.

## C2 Feedback learners measure unknowns and write them into the program

- **Type.** Observation.
- **Status.** Established for Frostbite D. Montezuma D's test history rests on
  an agent's summary of its transcript; its candidate order is from the files.
  The laser-phase line in all six Montezuma's Revenge learners is established
  (Replications §2.1, code lines).
- **Evidence.**
  - **Frostbite D:** `apf6-frostbite-d-20261207-a01`, `35783d46e27a`, 216 LOC.
    - Score 326,122.5 (sd 72,346), 324,509 at 108k frames, 20/20 game over.
    - Before candidate 1 it probes with `game_step` and measures floors
      `[56, 84, 109, 134, 159]` and air time 8 (P0 §2.2). Floors are hard-coded
      at L156.
    - Candidate 1, `2b8c105bc365`: 150 and 160 on training starts 0 and 1, both
      game over after about 904 decisions.
    - Candidate 2, `4210c403f323`, changes only `progress>=15` to `progress>=16`:
      160 on start 0, game over after 904 decisions.
    - Candidate 4, `cdc44fbf46aa`, also 76 LOC, differs from candidate 2 only in
      three door constants, set after isolating the door from a checkpoint:
      `x<122` → `x<128`, `x>126` → `x>130`, `tx=124` → `tx=129`. It scores 5,560
      on start 0 and 3,420 on start 1, game over after 1,000 and 821 decisions.
    - On start 0, 160 → 5,560 is like for like: same start, both natural endings
      within the test limit, and only the door constants differ. Checked in the
      transcript's test records and the candidate files.
  - **Montezuma's Revenge D:** `apf6-montezumarevenge-d-20261207-a01`,
    `83469650ffdc`, 537 LOC.
    - Score 1,326,090, 188,700 at 108k frames, 20/20 cap.
    - L17–18: `self.offset=4*(90-(sk if sk is not None else 85))` and
      `phase=(self.offset+o['episode_step']*4)%128`. The skull's x position at
      step 0 fixes the laser phase. Both lines first appear in candidate 7 of 18,
      `3df0eb8b98aa` (candidate files).
    - The candidate-level history comes from the learner's work files in the
      capsule (`dfs_laser.py`, `beforeclock.py`, `baseline*.py`) and an agent's
      summary of the transcript.
  - **Montezuma's Revenge, all six GPT-6.1-sol learners** (Replications §2.1).
    Every final program derives the laser phase from the skull's x position at
    the start, with its own constants:

    | Learner | Run | Policy | Line | 108k |
    |---|---|---|---|---:|
    | D, original | `apf6-montezumarevenge-d-20261207-a01` | `83469650ffdc` | `offset=4*(90-sk)`, L17–18 | 188,700 |
    | D rep2 | `apf6-montezumarevenge-d-20261209-rep2-a01` | `828bc748206a` | `clockoff=(85-sx)`, L19 | 64,460 |
    | D rep3 | `apf6-montezumarevenge-d-20261209-rep3-a01` | `cfa9cbaf7a24` | `phase=(90-Skull['x'])`, L7–8 | 44,450 |
    | B rep1 | `apf-ab-montezumarevenge-b-20261127-a01` | `a74be4ef50c5` | `startup=4*(90-sk['x'])`, L16–18 | 29,400 |
    | B rep2 | `apf6-montezumarevenge-b-20261209-rep2-a01` | `1f6bbf9e2ea5` | `offset=4*(90-sk['x'])-1.5`, L19 | 35,000 |
    | B rep3 | `apf6-montezumarevenge-b-20261209-rep3-a01` | `8c3632749c24` | `clock=4*(90-sk['x'])`, L8–10 | 40,300 |

    The three D runs share one recipe hash, the three B runs another. B has a
    shell and host-run tests but no game access, so these learners found the
    clock from test feedback alone.
  - **Frostbite D, two replicates** (Replications §4): `…-rep2-a01`,
    `2df300a9fd1d`, and `…-rep3-a01`, `3f02ad9f63dd`, 241,573 and 455,214 at
    108k frames. Both measured the game's motion with their own scripts. Rep3
    writes floe and player speed as a closed-form function of the level
    (L77–80) in place of its earlier runtime estimate.
- **Limitations.**
  - Three learners per recipe in Montezuma's Revenge and Frostbite, one
    elsewhere. Whether the replicates found the door constants of Frostbite D
    is not checked.
  - Necessity is tested only for the laser phase (C11), in the original
    program, where it holds.
- **Would change it.** Replicates in other games, showing whether the same
  facts are found again.

## C3 Structural revisions after specific failures precede the qualitative jumps

- **Type.** Observation. Candidate timelines were checked here against the
  candidate files, in order of modification time.
- **Status.** Established for when each change was introduced. A gain caused by
  the revision is not established, because the tests around it differ in
  length.
- **Evidence.**
  - **Donkey Kong D:** `apf6-donkeykong-d-20261207-a01`, `294dc54ecf56`,
    170 LOC.
    - Of 28 candidates, `def rivet` first appears in candidate 19,
      `00a7f252766b` (102 → 156 LOC).
    - Training tests from the transcript:
      - best before it: candidate 16, `865bcff6534a`, 21,400 (game over at
        2,280 decisions);
      - candidate 19 itself: 7,000 (game over at 659 decisions);
      - candidate 22, `4233d1cac1a6`: 48,600–49,300 on four starts, each at the
        6,000-decision test limit, and 166,400 at a 20,000-decision limit.
    - P0's "21k → 166k+" compares a game over with a longer test that hit its
      limit; it is not a like-for-like gain.
    - Score 1,373,505, 255,305 at 108k frames. It clears 124 rounds and ends at
      round 125 in a float32 singularity of the simulator.
  - **Frostbite D:** of 20 candidates, `airmaxv` first appears in candidate 15,
    `a7ebacfe7fb8` (182 LOC).
    - This follows the finding that inferring the level from score deltas
      saturates at level 9 (P0 §2.2).
    - Training tests from the transcript:
      - candidate 14, `a083d618e974`: 69,620 and 76,490 at a 5,000-decision
        limit;
      - candidate 15: 190,150 at a 10,000-decision limit.

      These are not comparable.
    - Code: init 0.5, L148
      `self.airmaxv = max(self.airmaxv, abs(sum(ds)/8))`, L150 sets the speed
      from it.
  - **DeepSeek Asterix L1:** `apf6t-asterix-l1-20261204-a01`, `6ab3c9ec3e8f`,
    305 LOC, 4,447,965, 20/20 cap.
    - Candidate 1, `f1a412dc584c` (159 LOC): a continuous greedy dx/dy
      controller.
    - Candidate 12 of 14, `32ee5cb861b9` (304 LOC), first adds `_LANE0 = 33`,
      `_LDY = 16`, `_NL = 8`, the horizon `_H`, a lane dynamic program and
      `self.speed`. The frozen file has `_H = 60` (L17). A `_lane_of` helper
      appeared once before, in candidate 2, and was dropped in candidate 3.
    - Eight DeepSeek Asterix L0 policies score 268–10,485, median 1.8k.
    - GPT-6.1-sol L0 has a discrete lane mode without feedback (C1). The same
      structure came from the prior in one model and from feedback in the other.
- **Limitations.**
  - Training scores around the Asterix revision were not extracted.
  - Three runs.
  - The revision and the gain coincide in time; the revision is not shown to
    cause the gain.
- **Would change it.** Evaluate the candidates just before and just after each
  revision on the same starts. This turns a coincidence in time into a
  before/after comparison. Approved on 8 December but deferred: the machine was
  busy with the study and evaluation queues, and `tools/evaluate.py` evaluates
  only a run's frozen policy, so candidates need a P1-style harness.

## C4 Feedback runs build up from small prototypes

- **Type.** Observation.
- **Status.** Established for six runs.
- **Evidence.** P0 §2.3, lines of code from the first to the final candidate:

  | Run | Policy | First → final LOC |
  |---|---|---|
  | Frostbite L1 | `d21805f3b92b` | 50 → 362 |
  | Seaquest B | `44d97a0229fb` | 8 → 188 |
  | Seaquest D | `7dc0fafa3031` | 95 → 208 |
  | Donkey Kong D | `294dc54ecf56` | 32 → 170 |
  | Montezuma's Revenge D | `83469650ffdc` | 99 → 537 |
  | Frostbite D | `35783d46e27a` | 76 → 216 |

  - Growth is overall, not strictly monotone: Frostbite D goes 176 → 168 at
    candidate 11, checked here.
  - GPT-6.1-sol L0 policies: median 722 LOC, n = 17.
- **Interpretation.** The smaller size of feedback programs comes from how they
  are built (probe first, then extend), not from pruning an L0-like program.
- **Limitations.** Six runs, two models, several conditions.

## C5 Where unknowns are resolved differs between zero-shot and feedback programs

- **Type.** Interpretation from a comparison of separate runs.
- **Status.** Hypothesis supported by cases.
- **Evidence.**
  - Frostbite L0, `ed26a7a599d7`: air time from a prior of 7.0, updated by an
    exponential moving average (`0.72*a + 0.28*obs`, clamped 3.2–13.5,
    L408–411). Score 7,721.
  - Frostbite D: measured floors as constants (L156); runtime estimates `vel`,
    `hvel` and `airmaxv` for floe speed, which varies by level (L105–151).
  - Enduro B, DeepSeek, `apf6t-enduro-b-20261204-a01`, `0d3d6cea18f2`, 213 LOC,
    999.95: runtime `steer` and `drift` (L128–137). JAXtari halves steering speed
    during the base game's 2,048-frame snow phase (`jax_enduro.py`, weather
    index 3), so this quantity varies during play.
  - P0 §2.1 has the further pairs.
- **Limitations.**
  - No run replaces an estimator with a measured constant, because the constants
    are measured before candidate 1.
  - Static and varying are checked against the source only for Enduro steering.
  - Cases, not counts.
- **Would change it.** Tabulate where unknowns are resolved for four or five
  matched L0/D pairs, with each unknown classified from the JAXtari source.

## C6 Enduro B under snow: identification without benefit

- **Type.** Intervention, 2 games × 3 settings of the estimate.
- **Status.** Established for this policy (P1).
- **Evidence.** Policy `0d3d6cea18f2`, 20 paired starts per cell, 800k-frame cap.
  The calibrated value is steer 5.15, drift 0.09, from five calibration starts
  whose per-episode means were 5.01–5.20.

  | Cell | Mean | Spin-out | ≥ 1,000 |
  |---|---:|---:|---:|
  | adaptive, original | 1,095.75 (estimate 5.15) | 4.03 % | 15/20 |
  | fixed at calibrated, original | 1,049.9 | 4.01 % | 14/20 |
  | fixed at initial 2.0, original | 466.05 | 7.35 % | 0/20 |
  | adaptive, snow | 518.95 (estimate 2.81) | 5.17 % | 1/20 |
  | fixed at calibrated, snow | 936.9 | 4.08 % | 15/20 |
  | fixed at initial 2.0, snow | 633.2 | 5.19 % | 5/20 |

  - Snow: `SnowWeatherMod` holds the weather at snow, and
    `steering_speed / steering_snow_factor` (2.0) halves steering. The expected
    estimate is therefore about 2.6.
  - Paired differences on the same starts:
    - adaptive − fixed at 2.0, original: +629.7, adaptive better on 20/20;
    - adaptive − fixed at calibrated, original: +45.9, adaptive better on 13/20;
    - adaptive − fixed at calibrated, snow: −417.9, fixed better on 17/20.
  - Interaction (R₂ − R₄) − (R₁ − R₃), adaptive against fixed at calibrated:
    −463.8, negative on 14/20 starts. Exact two-sided sign-flip test over the 20
    paired starts, computed here: p = 0.012.
  - The estimate is updated at L136 (`self.steer = 0.75 * self.steer + 0.25 * eff`)
    and divides the lane-change cost: `tmove = abs(cp - p_c) / self.steer`
    (L176).
- **Limitations.**
  - One policy, one model, one modification.
  - The cause of the loss (an inflated lane-change cost) is read from code, not
    isolated.
- **Would change it.** Feed the estimate only to the drift term, not to `tmove`,
  under snow.

## C7 Seaquest: comparable policies encode different exit rules

- **Type.** Observation (the divergence); intervention (the predicate).
- **Status.**
  - The divergence is established.
  - The predicate intervention is established for this policy, on the simulator
    it learned on and on `jaxtari-v1` (P1).
- **Evidence.**
  - P0 §1, modification evaluations of 10 policies, all with a 108k-frame cap:
    - `s1-b1-seaquest-free-20261116-a02`, `ee5d66ed6b4c`, 151 LOC: 171,800 →
      1,782 under unlimited oxygen, 20/20 cap. L30:
      `if y <= 46 and oxygen > self.last_oxygen:`.
    - `custom-s2-b1-seaquest-tests-20261118-a03`, `0b1224d9035e`, 191 LOC:
      209,019 → 463,571; 12 cap, 8 game over. L56–57 test `y <= 46` alone.
    - `custom-s1-b1-seaquest-tests-20261118-a01`: `oxygen >= 64`, 283,447 →
      267,669.
  - P1, 2×2 on both simulators, 108k cap, the same 20 starts. The patched L30
    reads `if y <= 46 and (oxygen > self.last_oxygen or oxygen >= 64):`. In
    parentheses, the share of decisions with `returning` set:

    | Simulator | Policy | Original game | Unlimited oxygen |
    |---|---|---:|---:|
    | `jaxatari` 0.1.0, learned on | original | 177,641.5 (12.1 %) | 1,787 (98.5 %); 20 cap |
    | | patched | 177,641.5, bit-identical on 20/20 | 266,892 (2.9 %); 20 game over |
    | `jaxtari-v1` | original | 14,340 (2.6 %) | 1,896 (98.0 %); 20 cap |
    | | patched | 14,340, bit-identical on 20/20 | 125,373 (0.9 %); 20 cap |

    On `jaxatari` the patched policy scores 50.2 % more with oxygen pinned than
    in the original game.

- **Limitations.**
  - The policy learned and was evaluated on `jaxatari` 0.1.0 (upstream commit
    `c805a3db`). On `jaxtari-v1` it scores 14,340 in the original game, so the
    matched run is the primary result.
  - The patch was written by the researcher.
  - The modification changes a rule (oxygen is pinned), not dynamics.
- **Would change it.** The same diagnosis on a second policy, or a learner that
  finds and repairs the predicate itself.

## C8 Competence of the best feedback controllers

- **Type.** Observation.
- **Status.** Established for these policies and this protocol. The replicates
  (established, Replications §1) show that neither the scores nor the cycling
  are typical of the recipe.
- **Evidence.** GPT-6.1-sol D, scores at 108k frames:

  | Policy | Run | Hash | 108k | 800k | Outcome |
  |---|---|---|---:|---:|---|
  | Donkey Kong D | `apf6-donkeykong-d-20261207-a01` | `294dc54ecf56` | 255,305 | 1,373,505 | |
  | Montezuma's Revenge D | `apf6-montezumarevenge-d-20261207-a01` | `83469650ffdc` | 188,700 | 1,326,090 | about 55 pyramid clears (P0, findings) |
  | Frostbite D | `apf6-frostbite-d-20261207-a01` | `35783d46e27a` | 324,509 | 326,122.5 | |
  | Kangaroo D | `apf6-kangaroo-d-20261207-a01` | `bdd973ab2cba` | 123,900 | 916,700 | three screens in a loop, no punch farming (P0 §3) |

  - The same model's L0 programs score 0 in Donkey Kong and Montezuma's Revenge
    (C1).
  - These are four of the eight GPT-6.1-sol D policies of 7 December. At 108k
    frames the others score 4,809.75 (King Kong), 18,327 (Ms. Pac-Man) and
    60,722 (Seaquest); Venture D's evaluation is incomplete (8,956 over the 16
    of 20 episodes without a policy response timeout).
  - Steady rate, from the held-out episodes: the mean scoring rate after 108k
    frames divided by the mean rate before is 1.01 for Donkey Kong D, 0.94 for
    Montezuma's Revenge D and 1.00 for Kangaroo D. Their 800k scores are 5.4,
    7.0 and 7.4 times their 108k scores; Donkey Kong's episodes end in round 125
    at about 574k frames. Frostbite D ends in game over, 17 of 20 episodes
    before 108k frames.
  - Replicates of the same recipes (Replications §1), 20 held-out starts each:

    | Policy | Run | Hash | 108k | 800k | Outcome |
    |---|---|---|---:|---:|---|
    | Donkey Kong D rep2 | `apf6-donkeykong-d-20261209-rep2-a01` | `8af8b3b27c99` | 291,705 | 523,655 | 20/20 game over at about 208k frames |
    | Montezuma's Revenge D rep2 | `apf6-montezumarevenge-d-20261209-rep2-a01` | `828bc748206a` | 64,460 | 64,460 | 20/20 game over, 20.7k–23.7k frames |
    | Montezuma's Revenge D rep3 | `apf6-montezumarevenge-d-20261209-rep3-a01` | `cfa9cbaf7a24` | 44,450 | 44,450 | 12 stall in the second level to the cap, 8 game over |
    | Frostbite D rep2 | `apf6-frostbite-d-20261209-rep2-a01` | `2df300a9fd1d` | 241,573 | 241,573 | 20/20 game over |
    | Frostbite D rep3 | `apf6-frostbite-d-20261209-rep3-a01` | `3f02ad9f63dd` | 455,214 | 457,866.5 | 20/20 game over |

    - Donkey Kong D rep2 scores above the original at 108k frames but does not
      cycle. The record reads it as a different design (a barrel-reachability
      planner, no outer-column sweep), not checked here.
    - A first Donkey Kong B learner, `apf6-donkeykong-b-20261209-rep1-a01`,
      `0532dcd87e3b`, scores 242,360.
  - All GPT-6.1-sol B and D learners in these three games, held-out means at
    108k frames: Donkey Kong D 255,305 and 291,705, B 242,360 and 83,800
    (`apf6t-donkeykong-b-sol-ptc-20261205-a01`); Montezuma's Revenge D 188,700,
    64,460 and 44,450, B 29,400, 35,000 and 40,300; Frostbite D 324,509, 241,573
    and 455,214, B 284,809 (`apf-ab-frostbite-b-20261127-a01`, 108k cap). The
    same model's L1 learners, which revise after host-run tests without a shell
    or the game, score 8,100 (Donkey Kong), 500 and 2,500 (Montezuma's Revenge)
    and 86,234.5 (Frostbite); Montezuma's Revenge C scores 9,100 and Frostbite A
    273,179.5. One or two learners per cell: not a condition comparison.
  - Matched to ESBM at a 20k-frame cap, sticky p = 0 (Baselines record; APF 20
    starts, ESBM 5 seeds where stated):

    | Game | APF policy | APF | ESBM | Note |
    |---|---|---:|---:|---|
    | Frostbite | Frostbite D | 75,778.5 | 3,426 | |
    | Seaquest | `apf-ab-seaquest-a-20261127-a01`, GPT-6.1-sol A, `e46c3c9b1e31` | 45,728 | 11,716 | |
    | Breakout | `apf6t-breakout-b-20261204-a01`, DeepSeek B, `5eda9a4729cb` | 621.6 | 206 | |
    | King Kong | `apf6-kingkong-d-20261207-a01`, `eb292dcaed49` | 2,699.5 | 2,726 | ESBM plays the first level only |
    | Asterix | `apf6t-asterix-d-20261203-a01`, DeepSeek D, `3ecacda1950b` | 49,980 | 96,600 | |
    | Kangaroo | Kangaroo D | 21,880 | 104,010 | not the same task: ESBM removes falling coconuts and repeats the first level |

    The record also lists published ALE scores. They come from other
    simulators, observation spaces and frame budgets, so they are context, not
    a matched comparison.
- **Limitations.**
  - Effective sample size (distinct returns of 20 episodes at 108k frames:
    Kangaroo 1, Donkey Kong 2, Montezuma's Revenge 14, Frostbite 20):
    - Donkey Kong ignores `state.random_key`. Its `-eval` and `-r1-eval`
      evaluations use disjoint seeds, but their 40 episodes give 2 distinct
      returns.
    - Montezuma's Revenge and Kangaroo start from NOOPs only (GC): 15 and 1
      distinct returns over 20 episodes at 800k frames.
  - Two or three learners in Donkey Kong, Montezuma's Revenge and Frostbite, one
    in Kangaroo.
  - JAXtari departs from the ALE in documented ways (GC: Montezuma's reward
    amounts, King Kong's missing rescue bonus). Published ALE scores are
    indicative only.
- **Would change it.** Agents trained in JAXtari under this protocol; replicates
  of Kangaroo D.

## C9 Robustness to sticky actions

- **Type.** Intervention on execution noise.
- **Status.** Established for these eight policies (P1 for Donkey Kong and
  Montezuma's Revenge, the Baselines record for the others).
- **Evidence.** 108k frames, 20 new starts per cell; percentages are of the
  held-out 108k mean at p = 0. GPT-6.1-sol unless marked:

  | Policy | p = 0.05 | p = 0.25 |
  |---|---|---|
  | Ms. Pac-Man D, `479514ec27d5` | | 16,772 (91.5 % of 18,327) |
  | Frostbite D | | 263,732.5 (81.3 % of 324,509) |
  | Seaquest A, `e46c3c9b1e31` | | 153,931 (78.0 % of 197,225.5) |
  | Breakout B, DeepSeek, `5eda9a4729cb` | | 383.4 (50.0 % of 767.1) |
  | Asterix D, DeepSeek, `3ecacda1950b` | | 245,240 (44.6 % of 549,870) |
  | Donkey Kong D | 246,550 (96.6 % of 255,305); 16 cap, 4 game over | 72,950 (28.6 %); range 12,100–151,800, all game over |
  | Kangaroo D | | 21,590 (17.4 % of 123,900) |
  | Montezuma's Revenge D | 11,255 (6.0 % of 188,700); range 600–74,100 | 3,635 (1.9 %); range 0–7,100, 13 game over |

  - The three lowest are the three policies that cycle through their games'
    screens (C8).
- **Interpretation.** Their loops depend on exact timing. Read from the
  Montezuma's Revenge code (fixed action sequences timed to a laser phase), not
  tested for the other two.
- **Limitations.**
  - The p = 0 reference is the held-out 108k checkpoint: other starts, and
    `tools/evaluate.py` instead of a researcher harness.
  - p = 0.25 is the ALE standard (Machado et al. 2018).
  - Eight policies from two models and three conditions; one per game.

## C10 Phoenix L0 under `fast_player`: identification that improves prediction and return

- **Type.** Intervention, 2 games × 2 settings of the estimate.
- **Status.** Established for this policy at a 24k-frame cap (P1): a four-start
  pilot, then 16 confirmation starts, 20 paired starts per cell.
- **Evidence.** `apf6-phoenix-l0-20261207-a01`, `502572c63651`. `fast_player`
  doubles the player's step from 4 to 8 px per decision. The fixed version
  removes L581–582, so `self.speed` stays at its initial 4.0, the original
  game's speed. The estimate is the step of the planner's motion model
  (L343–345).

  | Cell | Mean | Median [range] | Reached the cap | Final estimate | Prediction error | Deaths |
  |---|---:|---|---:|---:|---:|---:|
  | adaptive, original | 66,333 | 66,435 [56,300–69,200] | 20/20 | 3.98 | 0.34 px | 10 |
  | fixed, original | 66,504 | 66,540 [63,800–69,650] | 20/20 | 4.00 | 0.24 px | 19 |
  | adaptive, `fast_player` | 75,577 | 79,670 [38,310–83,460] | 15/20 | 7.27; 8.0 on 14 of 20 | 0.71 px | 55 |
  | fixed, `fast_player` | 55,474.5 | 51,515 [9,980–80,600] | 7/20 | 4.00 | 1.79 px | 69 |

  - Paired on the same starts: adaptive − fixed is +20,102.5 under
    `fast_player`, adaptive better on 18/20, and −171 on the original game.
  - Interaction (R₂ − R₄) − (R₁ − R₃): +20,273.5, positive on 19/20 starts.
    Exact two-sided sign-flip test, computed here: p < 0.001. The record's
    bootstrap 95 % interval is [+11,201, +29,828].
  - Pilot alone (4 starts): +15,207.5; confirmation alone (16 starts):
    +21,540.
- **Interpretation.** Against C6, the same kind of mechanism helps here and
  hurts in Enduro B. The difference is plausibly where the estimate enters the
  decision: here the step of a forward model, there the divisor of a cost.
- **Limitations.**
  - 24k frames, not the 108k of the held-out evaluations.
  - One policy, from a different model and condition than C6.
- **Would change it.** The same cells at 108k frames; one program whose estimate
  can be routed to either use.

## C11 Montezuma's Revenge D: the measured laser phase is needed

- **Type.** Intervention.
- **Status.** Established for this policy (phase-ablation record).
- **Evidence.** `apf6-montezumarevenge-d-20261207-a01`, `83469650ffdc`. The
  ablated version fixes `self.offset` at 20 instead of measuring it in L17; 20
  is the line's own value for a skull at x = 85. Nothing else changes. Measure:
  whether the first laser gate is crossed without dying.

  | Starts | Frames | Version | Mean | First gate crossed | Laser deaths |
  |---|---:|---|---:|---:|---:|
  | start-up delay 0, 1, …, 30 frames (n = 31) | 24k | as learned | 51,500 | 31/31 | 0 |
  | | | offset fixed | 29,567.7 | 17/31 | 46 |
  | delay 0, 4, …, 124 frames, one laser period (n = 32) | 24k | as learned | 51,812.5 | 32/32 | 0 |
  | | | offset fixed | 7,281.2 | 4/32 | 101 |
  | the run's 20 held-out starts | 108k | as learned | 188,700 | 20/20 | 0 |
  | | | offset fixed | 139,985 | 15/20 | 15 |

  - With the offset fixed, the program dies at the first gate for delays of
    0–13 frames and crosses for 14–30; over the whole period it crosses only at
    16, 20, 24 and 28 frames. The five held-out starts it loses have delays of
    1, 3, 7, 12 and 12 frames.
  - Where it crosses, it scores as the original does: 177,900–196,300 on the
    held-out starts, against 176,900–198,300.
  - The original's 20 returns equal the held-out evaluation's 108k checkpoint
    returns, and 4·(90 − x) of the skull's start position recovers the delay
    to within 3 frames, modulo 128, on every start. Both checked here from the
    record's rows.
  - Mechanism, from the record's reading of the JAXtari source: the beams run
    on a hidden 128-frame cycle, lethal for 92 frames and off for 36. The
    program waits for phase 64 before every laser sprint (L151–160, L261);
    with the measured offset that is the start of the off window.
- **Limitations.**
  - One policy and one fixed value. By the mechanism, another value would move
    the window of working delays around the period; not run.
  - The sweeps' seeds were chosen for their delay.

## Open work

1. **C3, before and after each revision.** Approved; deferred until the machine
   is free and a P1-style harness can evaluate candidates (C3).
2. **Baselines.** One matched published baseline so far, ESBM at a 20k-frame cap
   (C8). Agents trained in JAXtari under this protocol remain open; so does the
   check of the record's other published numbers against their papers.
3. **C10 at 108k frames.** The Phoenix cells ran to 24k frames.
4. **Seaquest L1 (GPT-6.1-sol).** Its evaluation has no result yet (Figure 8a).
5. **P1 derived policies.** RESULTS.json points to policies in another session's
   scratch space. Commit them, or the diffs, if a reader needs to rerun a cell.
6. **Optional, C5.** For four or five matched L0/D pairs, tabulate where each
   unknown is resolved. This turns R2 from cases into counts.
7. **Replicates in the figures.** Figures 2a and 8 show the first learner of
   each cell. Re-extract `data.json` and draw the replicates beside them.
8. **Frostbite D rep3, closed-form law against a runtime estimate.** A 2 × 2
   with static ice is in the main checkout, not yet committed. Before it enters:
   label the runtime-estimate arm as the researcher's variant, and find out why
   the closed-form arm's floe-velocity error on the original game (0.876 px)
   equals the runtime arm's.
9. **Asterix L0, calibration removed.** The first intervention on R0's
   hypothesis; running.
