# Evidence ledger

This file holds one entry per claim in [SKELETON.md](SKELETON.md).

**Types**
- *Observation*: measured, with nothing manipulated.
- *Intervention*: the game or the program was changed, and the effect measured.
- *Interpretation*: an inference from observations.

**Status**
- *Established*: the committed records support it.
- *Preliminary*: measured, but no committed record holds it yet.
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

**Intervention cells (P1).** These ran in a researcher harness outside
`tools/evaluate.py`. It runs in-process, on `jaxtari-v1`, with fresh seeds
outside the run registry. Its base returns therefore differ from the held-out
records. Every P1 number is *preliminary* until the policies, diffs, seeds and
results are committed as an analysis.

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
  | Phoenix | `apf6-phoenix-l0-20261207-a01` | `502572c63651`, 655 LOC | 552,723 | status `completed_with_limitations` |
  | Ms. Pac-Man | `apf6-mspacman-l0-20261205-a01` | `f8e503379735` | 1,236.5 | DeepSeek L0: 2,004 |

  - The Phoenix mean includes 4 incomplete-prefix episodes (360k–496k).
  - The 17 GPT-6.1-sol L0 policies are 429–1,045 lines long, median 722.
  - 24 policies from eight games were read against the rubric (L0 analysis).
  - A static scan of all 64 L0 policies (17 GPT-6.1-sol, 47 DeepSeek) found an
    online parameter estimate in 9 of 17 against 15 of 47. These are pattern
    detections, not mechanisms (PR #87 review); P0 supersedes the scan.
- **Limitations.**
  - One GPT-6.1-sol sample per game.
  - Causes of the zero scores are read from code.
  - Ms. Pac-Man runs against the grounding explanation.
- **Would change it.** Replicate the GPT-6.1-sol L0 runs in two or three games.
  Six DeepSeek Asterix replicates already show a spread of 268–10,485.

## C2 Feedback learners measure unknowns and write them into the program

- **Type.** Observation.
- **Status.** Established for Frostbite D. Montezuma D's sequence rests on an
  agent's summary of its transcript.
- **Evidence.**
  - **Frostbite D:** `apf6-frostbite-d-20261207-a01`, `35783d46e27a`, 216 LOC.
    - Score 326,122.5 (sd 72,346), 324,509 at 108k frames, 20/20 game over.
    - Before candidate 1 it probes with `game_step` and measures floors
      `[56, 84, 109, 134, 159]` and air time 8 (P0 §2.2). Floors are hard-coded
      at L156.
    - Candidate 1, `2b8c105bc365`: training returns 150 and 160. Both are game
      overs, after about 904 decisions.
    - Candidate 4, `cdc44fbf46aa`, also 76 LOC: training returns 5,560 and 3,420.
      Both are game overs, after 1,000 and 821 decisions. It sets the door's x
      after isolating it from a checkpoint.
    - Both episodes end naturally, so this gain is like for like. Checked in the
      transcript's test records.
  - **Montezuma's Revenge D:** `apf6-montezumarevenge-d-20261207-a01`,
    `83469650ffdc`, 537 LOC.
    - Score 1,326,090, 188,700 at 108k frames, 20/20 cap.
    - L17–18: `self.offset = 4*(90 - sk)` and
      `phase = (offset + 4*episode_step) % 128`. The skull's x position at step 0
      fixes the laser phase.
    - The candidate-level history comes from the learner's work files in the
      capsule (`dfs_laser.py`, `beforeclock.py`, `baseline*.py`) and an agent's
      summary of the transcript.
- **Limitations.**
  - One run per game.
  - Whether the measured fact is needed is untested (C11).
- **Would change it.** The phase ablation (C11) showing that calibration is or is
  not needed.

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
      `_LDY = 16`, `_NL = 8`, `_lane_of`, a lane dynamic program and
      `self.speed`. The frozen file has `_H = 60` (L17).
    - Eight DeepSeek Asterix L0 policies score 268–10,485, median 1.8k.
    - GPT-6.1-sol L0 has a discrete lane mode without feedback (C1). The same
      structure came from the prior in one model and from feedback in the other.
- **Limitations.**
  - Training scores around the Asterix revision were not extracted.
  - Three runs.
  - The revision and the gain coincide in time; the revision is not shown to
    cause the gain.
- **Would change it.** Evaluate the candidates just before and just after each
  revision on the same held-out starts. This is cheap, and it turns a
  coincidence in time into a before/after comparison. It needs evaluation runs,
  so it needs a mandate.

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
- **Status.** Preliminary (P1).
- **Evidence.** Policy `0d3d6cea18f2`. The calibrated value is steer 5.15, drift
  0.09, from separate starts whose per-episode means were 5.01–5.20.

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
  - The decision rule is `tmove = abs(cp - p_c) / self.steer` (L167).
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
  - The predicate intervention is preliminary (P1), and its simulator does not
    match the one the policy learned on.
- **Evidence.**
  - P0 §1, modification evaluations of 10 policies, all with a 108k-frame cap:
    - `s1-b1-seaquest-free-20261116-a02`, `ee5d66ed6b4c`, 151 LOC: 171,800 →
      1,782 under unlimited oxygen, 20/20 cap. L30:
      `if y <= 46 and oxygen > self.last_oxygen:`.
    - `custom-s2-b1-seaquest-tests-20261118-a03`, `0b1224d9035e`, 191 LOC:
      209,019 → 463,571; 12 cap, 8 game over. L56–57 test `y <= 46` alone.
    - `custom-s1-b1-seaquest-tests-20261118-a01`: `oxygen >= 64`, 283,447 →
      267,669.
  - P1, 2×2 on `jaxtari-v1`, 108k cap, 20 starts. The patched L30 reads
    `(oxygen > self.last_oxygen or oxygen >= 64)`:

    | Policy | Original game | Unlimited oxygen |
    |---|---:|---:|
    | original | 14,340 | 1,896 (98.0 % of decisions held in `returning`) |
    | patched | 14,340, returns bit-identical | 125,373 (0.9 % of decisions) |

- **Limitations.**
  - The policy learned and was evaluated on `jaxatari` 0.1.0 (source commit
    `dce3c480`). The P1 base of 14,340 against 171,800 is most likely that
    difference.
  - The patch was written by the researcher.
  - The modification changes a rule (oxygen is pinned), not dynamics.
- **Would change it.** The same 2×2 on `jaxatari` (pending).

## C8 Competence of the best feedback controllers

- **Type.** Observation.
- **Status.** Established for these policies and this protocol.
- **Evidence.** GPT-6.1-sol D, scores at 108k frames:

  | Policy | Run | Hash | 108k | 800k | Outcome |
  |---|---|---|---:|---:|---|
  | Donkey Kong D | `apf6-donkeykong-d-20261207-a01` | `294dc54ecf56` | 255,305 | 1,373,505 | |
  | Montezuma's Revenge D | `apf6-montezumarevenge-d-20261207-a01` | `83469650ffdc` | 188,700 | 1,326,090 | about 55 pyramid clears (P0, findings) |
  | Frostbite D | `apf6-frostbite-d-20261207-a01` | `35783d46e27a` | 324,509 | 326,122.5 | |
  | Kangaroo D | `apf6-kangaroo-d-20261207-a01` | `bdd973ab2cba` | 123,900 | 916,700 | three screens in a loop, no punch farming (P0 §3) |

  The same model's L0 programs score 0 in Donkey Kong and Montezuma's Revenge
  (C1).
- **Limitations.**
  - Effective sample size:
    - Donkey Kong ignores `state.random_key`. Its `-eval` and `-r1-eval`
      evaluations use disjoint seeds, but their 40 episodes give 2 distinct
      returns.
    - Montezuma's Revenge and Kangaroo start from NOOPs only (GC): 15 and 1
      distinct returns over 20 episodes.
  - One learner per game.
  - JAXtari departs from the ALE in documented ways (GC: Montezuma's reward
    amounts, King Kong's missing rescue bonus). Published ALE scores are
    indicative only.
- **Would change it.** Baselines on the same simulator and protocol; a second
  learner per game.

## C9 Robustness to sticky actions

- **Type.** Intervention on execution noise.
- **Status.** Preliminary (P1).
- **Evidence.** 108k frames, 20 starts per cell:

  | Policy | p = 0.05 | p = 0.25 |
  |---|---|---|
  | Donkey Kong D | 246,550 (96.6 % of 255,305); 16 cap, 4 game over | 72,950 (28.6 %); range 12,100–151,800, all game over |
  | Montezuma's Revenge D | 11,255 (6.0 % of 188,700); range 600–74,100 | 3,635 (1.9 %); range 0–7,100, 13 game over |

- **Limitations.**
  - The P1 harness, compared against the held-out base.
  - p = 0.25 is the ALE standard (Machado et al. 2018).

## C10 Phoenix L0 under `fast_player` (pending)

- **Type.** Intervention.
- **Status.** Pending.
- **Evidence.** P1 pilot: 4 starts, 24k frames.

  | Cell | Mean | Estimate | Prediction error | Deaths |
  |---|---:|---|---:|---:|
  | adaptive, original | 66,477.5 | 4.0 | 0.34 px | 0–2 |
  | fixed, original | 67,925 | 4.0 | | |
  | adaptive, `fast_player` | 76,812.5 | 8.0 in 3 of 4; 4.25 in 1 | about 0.69 px | 3–4 |
  | fixed, `fast_player` | not run | | | |

- **Note.** Return rises under the modification, so return does not
  discriminate. Lead with the estimate, the prediction error and deaths.

## C11 Montezuma's Revenge D laser-phase ablation (pending)

- **Type.** Intervention.
- **Status.** Pending. A separate session is running it.
- **Design.** Fixed offset against offset calibrated from the skull, under
  varied initial NOOPs. The measure is laser crossings survived.

## Open work

1. **C7, Seaquest.** Run all four cells on the simulator the policy learned on,
   `jaxatari`.
2. **C10, Phoenix L0 under `fast_player`.** The fixed-estimate cell decides.
   - On the original game, fixed and adaptive score alike: 67,925 and 66,478.
   - Return rises under the modification, so return alone cannot settle it.
3. **C11, Montezuma phase ablation.** A separate session is running it.
4. **C3, before and after each revision.** Evaluate the candidates just before
   and just after each revision on the same held-out starts. This needs a
   mandate, because these are evaluation runs.
5. **P1 record.** Commit a record of all intervention cells: policies, diffs,
   seeds and results. Until then, every P1 number is preliminary.
6. **Baselines.**
   - Reference: agents trained in JAXtari, or published ALE numbers with the
     simulator differences stated.
   - Protocol: 108k frames, sticky actions at p = 0.25.
7. **Optional, C5.** For four or five matched L0/D pairs, tabulate where each
   unknown is resolved. This turns R2 from cases into counts.
