# P0 Mechanism-Level Verification: Relocation of Adaptation, Million-Score Policies, and Proxy-Signal Brittleness

**Date:** 2026-12-08  
**Scope:** Read-only primary-source, within-run candidate-history (`private/candidates/`), transcript (`private/radix-transcript.jsonl.gz`), and evaluation-artifact verification following [game-challenges-20261208](../game-challenges-20261208/README.md) (PR #86) and [l0-policy-mechanisms-20261208](../l0-policy-mechanisms-20261208/README.md) (PR #87). Asteroids (23 policies) is excluded as noise. All identifiers below reference run IDs, 12-character frozen `policy.py` SHA-256 prefixes, and line ranges.

---

## Executive Findings

1. **Selective relocation of adaptation — not universal estimator removal or within-run pruning.**
   - An earlier pattern-based corpus scan reported `0/35` online parameter estimators across `gpt-6.1-sol` feedback arms (`L1`, `A–D`); that figure was a regex artifact (missing leading-dot decimals such as `.65*`, local/dict EMA updates, and sliding windows) and is superseded here.
   - Manual source inspection across matched `L0` vs. feedback policies and six within-run revision histories reveals a **selective split**: **static environment constants** (`airtime`, `floors`, `bullet_speed`, `walls`, `oxygen_rate`) relocate from `L0`'s deployed estimators into pre-deployment probing *before* Candidate 1 is written, while **episode-varying / non-stationary estimators** (`Frostbite D` `self.vel` and late-added `self.airmaxv`, `Seaquest B` final-candidate `self.speeds[cat]`, `Seaquest D` `vx` EMA, `Montezuma D` step-0 laser-clock `self.offset`, `Enduro B` `self.steer`/`self.drift`, `Asterix L1` `self.speed`) are retained or actively added late in feedback runs.
   - All six reconstructed feedback runs grow **monotonically upward** from 8–99 LOC to 170–537 LOC. The cross-sectional LOC drop (`L0` median 758 LOC vs. feedback 176–264 LOC) reflects a shift in synthesis regime (blind one-shot hedging vs. probe-first incremental elaboration), not within-run pruning. (Six runs challenge within-run compression as a general pattern without universally excluding it.)
2. **Behavioral equivalence conceals sharp mechanistic differences (Seaquest `unlimited-oxygen`).**
   - Under `UnlimitedOxygenMod` (which pins `oxygen = 64`), two comparably competent Seaquest policies diverge by **−99.0%** (`171,800 → 1,782`, 20/20 horizon cap) vs. **+121.8%** (`209,019 → 463,571`) because one latched its surfacing-exit transition on an incidental sensor derivative (`oxygen > self.last_oxygen`) while the other checked geometry directly (`y <= 46`).
3. **Both >1M Arm-D policies perform genuine full-game cycling, with one simulator singularity.**
   - `Donkey Kong D` (`1,373,505.0`, 170 LOC) clears **124 full Level 1↔2 rounds** using closed-loop relative-velocity avoidance, a two-column fireball-gated `rivet()` FSM, and a per-round hammer barrel-smashing stop. Its 40/40 identical natural `game_over` at ~574,425 frames is caused by an exact JAXtari Round-125 float32 singularity (`0.0 + 0.008 * 125 == 1.0`).
   - `Montezuma's Revenge D` (`1,326,090.0`, 537 LOC) completes **~55+ full pyramid clears** via a 32-room state-triggered FSM with offline checkpoint-searched macros and one-shot step-0 hidden laser-clock calibration (`self.offset = 4*(90-sk)`).
4. **Frostbite D (`326,122.5`, 216 LOC) is the cleanest reconstructed autonomous-experimentation trajectory:** pre-code probing of static geometry, checkpoint-based igloo-door localization, diagnosis of level-9 speed saturation leading to a new online estimator (`self.airmaxv`), and experimental verification of `FIRE` floe reversal.

---

## 1. Seaquest `unlimited-oxygen`: Mechanistic Divergence Under Behavioral Equivalence

In JAXtari `seaquest_mod_plugins.py` (`L105–L118`):
- `UnlimitedOxygenMod` is a post-step override setting `oxygen = 64` after every step (`Δoxygen == 0` always; 6-diver surfacing awards full oxygen bonus).
- `GravityMod` shifts `player_y += 1` every 4 frames (+1 px downward drift per decision).

Across the 10 historical Seaquest policies evaluated on 20 held-out episodes (108k-frame cap):

| Run ID (frozen `sha256[:12]`, LOC) | Base Mean | `unlimited-oxygen` (Δ) | `unlimited-oxygen` Endings | `gravity` (Δ) | Surfacing-Exit Predicate |
|---|---:|---:|---|---:|---|
| `s1-b1-seaquest-free-20261116-a02` (`ee5d66ed6b4c`, 151) | 171,800 | **1,782 (−99.0%)** | **20/20 `cap_reached`** (`1,750–1,950`) | 20,767 (−87.9%) | `y <= 46 and oxygen > self.last_oxygen` (`L30–L34`) |
| `classic-seaquest-20261119-a01` (227) | 261,745 | 177,842 (−32.1%) | 20/20 `game_over` | 74,434 (−71.6%) | `y < 49 and (oxygen > prev_oxygen or oxygen >= 63)` (`L41`) |
| `custom-s1-b1-seaquest-tests-20261118-a01` (152) | 283,447 | 267,669 (−5.6%) | 15 `game_over`, 5 `cap` | 27,381 (−90.3%) | `y <= 46 and oxygen >= 64` (`L71`) |
| `s2-b1-seaquest-tests-20261116-a01` (`8f620ed45f2f`, 197) | 184,306 | 184,704 (+0.2%) | 20/20 `game_over` | **8,588 (−95.3%)** | `y <= 46 and oxygen >= 63 and divers < 6` (`L53`) |
| `custom-s1-b1-seaquest-free-20261118-a01` (`fa27f79b9682`, 191) | 244,606 | 245,795 (+0.5%) | 20/20 `game_over` | **164,949 (−32.6%)** | `oxygen >= 64` resets flag; re-set if `divers >= 6` (`L46–L48, L87`) |
| `custom-s2-b1-seaquest-scalar-20261118-a01` (153) | 97,852 | 102,490 (+4.7%) | 20/20 `game_over` | 56,040 (−42.7%) | `oxygen >= oxygen_max*0.98 and refill_ticks >= 4` (`L75`) |
| `custom-classic-seaquest-20261119-a01` (190) | 164,654 | 184,645 (+12.1%) | 20/20 `game_over` | 71,532 (−56.6%) | `divers < last_divers or (oxygen >= 63 and y <= 48)` (`L45`) |
| `s1-b1-seaquest-tests-20261116-a02` (192) | 153,446 | 183,700 (+19.7%) | 20/20 `game_over` | 103,033 (−32.9%) | `oxygen < 64` guard only (`L62`) |
| `custom-s2-b1-seaquest-tests-20261118-a03` (`0b1224d9035e`, 191) | 209,019 | **463,571 (+121.8%)** | **12 `cap`, 8 `game_over`** (`339k–526k`) | 48,807 (−76.6%) | `if y <= 46: self.surfacing = False` (`L56–L57`) |
| `s2-b1-seaquest-scalar-20261116-a01` (179) | 39,648 | **90,463 (+128.2%)** | 20/20 `game_over` | 17,199 (−56.6%) | Normalized `oxygen / oxygen_max` (`L137`) |

- **Exact failure trace (`s1-b1-seaquest-free-20261116-a02`, `ee5d66ed6b4c`):** After its first 6-diver pickup (`L33`), `self.returning` latches `True`. Under `UnlimitedOxygenMod`, `oxygen == self.last_oxygen == 64` permanently, so `L30` never clears `self.returning`. Target locks to `ty = 40` (`L70`) while collision avoidance (`L129–L139`) dodges the surface patrol until the 108k-frame cap in all 20 episodes.
- **Gravity contrast:** `s2-b1-seaquest-tests-20261116-a01` (`8f620ed45f2f`, −95.3%) runs a 6-step beam forward simulator (`L105–L120`) whose zero-gravity rollouts compound a 6-px vertical error; `custom-s1-b1-seaquest-free-20261118-a01` (`fa27f79b9682`, −32.6%) uses a 1-step greedy action scorer (`L130–L184`).

---

## 2. Selective Relocation of Adaptation & Reconstructed Learning Histories

### 2.1 Matched-Game Code Contrast (`L0` vs. Feedback)

| Quantity Class | At `L0` (Zero-Shot Synthesis) | In Feedback Arms (`L1`, `A–D`) | Verified References (`run_id`, `sha256[:12]`, lines) |
|---|---|---|---|
| **Static physics & geometry** (airtime, floors, walls, bullet speed, fire cadence, oxygen rate, lane structure) | Estimated online at runtime | Measured offline via probes and compiled in as constants | `apf6-frostbite-l0-20261205-a01` (`ed26a7a599d7`, `L9–L30, L410`) vs. `apf6-frostbite-d-20261207-a01` (`35783d46e27a`, `L19–L24, L100, L156`); `apf6-seaquest-l0-20261205-a01` (`890b2ac966b9`, `L34–L56, L557–L620`) vs. `apf-ab-seaquest-b-20261127-a01` (`44d97a0229fb`) |
| **Episode-varying dynamics** (escalating floe/enemy/wave speeds, weather steering, episode clock phase) | Estimated online | **Retained or added late in the run** when failures expose non-stationarity | `apf6-frostbite-d-20261207-a01` (`35783d46e27a`, `self.vel`, `self.hvel`, `self.airmaxv`, `L105–L151`); `apf6-frostbite-l1-20261207-a01` (`d21805f3b92b`, `L35`); `apf-ab-seaquest-b-20261127-a01` (`44d97a0229fb`, `self.speeds[cat]`, `L30`); `apf6-seaquest-d-20261207-a01` (`7dc0fafa3031`, `L83`); `apf6t-enduro-b-20261204-a01` (`0d3d6cea18f2`, `self.steer`/`self.drift`, `L128–L137`); `apf6t-asterix-l1-20261204-a01` (`6ab3c9ec3e8f`, `self.speed`, `L97–L106`); `apf6-montezumarevenge-d-20261207-a01` (`83469650ffdc`, `self.offset`, `L17–L18`) |

### 2.2 Reconstructed Within-Run Trajectory: `Frostbite D` (`apf6-frostbite-d-20261207-a01`, `35783d46e27a`, 216 LOC, `326,122.5`)

1. **Attempts 1–12 (Pre-code probing):** Opened a live session (`game_open`/`game_reset`), executed `game_step` probes (`[5]*N`, `[2]*8+[5]*8`, `[8]*8`), and parsed `reports.history_rows` to measure `floors = [56, 84, 109, 134, 159]`, `ice_y = [98, 122, 147, 172]`, and `airtime = 8` *before* writing Candidate 1.
2. **Candidate 1 (`att=13–14`, `2b8c105bc365`, 76 LOC, train `155.0`):** Compact controller with measured static geometry compiled in and EMA floe tracking (`L17`). Builds a complete igloo (160 pts) then stalls outside the door (`x=122..126`).
3. **Candidate 4 (`att=25–29`, `cdc44fbf46aa`, 76 LOC, train `4,490.0`):** Used `game_clone(label="igloo16shore")` + `game_step` to isolate the igloo door (`x=128..130`), jumping 28× from a single constant fix.
4. **Candidates 5–14 (`att=31–65`, `126 → 173 LOC`, train `5,158 → 73,055`):** Replaced EMA with last-8 sliding window (`self.deltas`), wrote `deaths.py`, added shore-bear simulation and score-delta level speed (`1.5 + 0.5*level`).
5. **Candidate 15 (`att=70–71`, `a7ebacfe7fb8`, 182 LOC, train `190,150` at 10k dec, val-1 `52,380`):** Wrote `samples.py`, discovered score-delta level inference saturates at level 9 (90 pts/block), and **synthesized a new online speed estimator `self.airmaxv`** (`L146–L151`) to infer player speed for levels ≥ 9.
6. **Candidates 17–20 (`att=78–95`, `205 → 216 LOC`, train `328,050` at 20k dec, val-4 `54,838` at 4k dec):** Rolled out to a trapped state, tested `actions=[1,0,0,0]` (`FIRE`) experimentally to verify floe-direction reversal, and added `FIRE` reversal (`L181–L186`).

### 2.3 Other Reconstructed Trajectories & Counterexamples
- **Monotonic growth in all five additional audited runs:** `Frostbite L1` (`d21805f3b92b`, 50→362 LOC, adds EMA at C02); `Seaquest B` (`44d97a0229fb`, 8→188 LOC, adds `self.speeds[cat]` at C18/frozen); `Seaquest D` (`7dc0fafa3031`, 95→208 LOC, adds `vx` EMA at C13/frozen); `Donkey Kong D` (`294dc54ecf56`, 32→170 LOC); `Montezuma D` (`83469650ffdc`, 99→537 LOC).
- **DeepSeek feedback counterexamples:** `apf6t-enduro-b-20261204-a01` (`0d3d6cea18f2`, 213 LOC, `1,000.0` pts) estimates `self.drift` and `self.steer` online (`L128–L137`); `apf6t-gravitar-a-s2-20261206-a01` (`f2c3e5cdf765`, 647 LOC, `6,780.0` pts) retains velocity EMA (`L108`) inside an A* planner.
- **Identifiability × Representability in Asterix:** `apf6-asterix-l0-20261205-a01` (`e79b7c6909a8`, 550 LOC, `4.87M` cap) succeeds at `L0` because it synthesizes a discrete structural switch (`self.vertical_mode = 1` discrete 16-px lanes vs. `2` continuous motion, `L232–L253`). `apf6t-asterix-l0-20261208-rep3-a01` (`519592ed06f1`, `10.5k`; DeepSeek `L0` median `1.8k`, `n=8`) only represents continuous 2D motion (`L143–L157`); `L1` feedback (`apf6t-asterix-l1-20261204-a01`, `6ab3c9ec3e8f`, `4.45M`) triggers structure revision to an 8-lane 60-step DP while retaining online `self.speed` estimation (`L97–L106`).

---

## 3. Forensic Audit of the >1M Arm-D Policies

### 3.1 Donkey Kong D (`apf6-donkeykong-d-20261207-a01`, `294dc54ecf56`, 170 LOC)
- **Evaluations:** Two 20-episode held-out panels (`-eval` & `-r1-eval`, 40 episodes total) yielded identical distributions: **`1,373,505.0 ± 256.4`** (34×`1,373,400`, 6×`1,374,100`; 108k checkpoint `255,305.0`), **40/40 natural `game_over`** at `574,423–574,432` frames.
- **Mechanism:** Hybrid waypoint FSM + closed-loop relative-velocity jumping (`L65–L80`) + ladder safety gates (`L85–L101`) + intentional per-round hammer barrel-smashing stop (`tx=89` round 0, `tx=65` rounds ≥ 1, `L37–L55`, +2.4k–3.2k/round bounded by JAXtari's 654-frame hammer timer) + dedicated two-column closed-loop fireball-gated `rivet()` FSM (`L105–L168`, introduced via full Level-2 restructuring at C19, jumping 21k → 166k+). Verified `online_param_est=False` (only 1-step `vx` and `self.round`).
- **Round-125 simulator singularity & RNG note:** In `jax_donkeykong.py` (`L646–L650`), Stage-2 fireball reversal probability reaches `float32(0.0 + 0.008 * 125) == 1.0` on Round 125, making `direction_change_prob = 1.0`. The fireball vibrates in place (`vx == 0`), deadlocking `rivet()`'s `e[3] > 0` gate (`L138`) until the timer kills Mario 3 times. Separately, `jax_donkeykong.py` (`L699, L925`) ignores `state.random_key` for barrel/fireball RNG, so only `noop_native_frames ∈ [0, 29]` varies episodes (`noop ≤ 24 → 1,373,400`; `noop ≥ 26 → 1,374,100`).

### 3.2 Montezuma's Revenge D (`apf6-montezumarevenge-d-20261207-a01`, `83469650ffdc`, 537 LOC)
- **Evaluation:** 20 held-out episodes: **`1,326,090.0 ± 20,667.8`** (`1,296,100–1,366,100`; 108k checkpoint `188,700.0`), **20/20 `cap_reached`** at 800k frames. Identical `noop_native_frames` yield bit-identical returns.
- **Mechanism:** State-triggered 32-room hierarchical FSM cycling **~55+ full pyramid clears** (Level 0 → Level 1 → Level 2+ loop), combining offline checkpoint BFS/DFS/grid-searched macros (`self.seq`) with live `Skull`/`Spider`/`Platform` synchronization, intentional death-warp in `ropekey` (`L363, L372`), and a +6,000 treasure-room sweep (`L530–L533`). Line 1 `KEY_PLAN` is unused dead code from C06.
- **Step-0 latent clock calibration (`L17–L18`):** Because laser gates are unobserved and shift with startup noops on a 128-frame clock, C07 introduced closed-form calibration from initial Room-0 `Skull.x`: `self.offset = 4*(90-(sk if sk is not None else 85))`, `phase = (self.offset + o['episode_step']*4) % 128`. Without it (C06), open-loop `KEY_PLAN` failed on 3/4 training seeds. For the causal phase-calibration ablation (`Original` vs. fixed `c=20` across NOOP `0–30`, the full 128-frame cycle, and 20 held-out 108k-frame eval seeds) and stage-by-stage discovery reconstructions of both >1M Arm-D runs, see [montezuma-phase-ablation-20261208](../../evaluations/montezuma-phase-ablation-20261208/README.md).
- **Contrast check (`Kangaroo D`, `apf6-kangaroo-d-20261207-a01`, `bdd973ab2cba`, 164 LOC, `916,700.0 ± 0.0`):** Legitimate 3-level cyclic clearing dispatched by `len(platforms)` with reactive monkey-punching (`L16–L30`), not punch-farming.

---

## 4. Prioritized P1 Intervention Plan

1. **Enduro B × `snow` (run first — ~2.5 min/20 eps):** `apf6t-enduro-b-20261204-a01` (`0d3d6cea18f2`, `1,000.0` base, `7.7s/ep`), 2×2 adaptive vs. dry-road calibrated fixed (`self.steer`, `self.drift`) × original vs. `snow`, logging parameter trajectories and spin-outs.
2. **Seaquest `unlimited-oxygen` predicate fix:** Minimal edit to `s1-b1-seaquest-free-20261116-a02` (`ee5d66ed6b4c`, `L30`) evaluated alongside original under base and `unlimited_oxygen`.
3. **Sticky-action controls (`p_sticky ∈ {0.05, 0.25}`):** `Donkey Kong D` (`294dc54ecf56`) and `Montezuma's Revenge D` (`83469650ffdc`) to quantify execution-disturbance robustness.
4. **Phoenix L0 × `fast_player` (primary causal adaptation test — pilot first at 24k frames):** `apf6-phoenix-l0-20261207-a01` (`502572c63651`, `552,723` base, `131 ms/dec`), 2×2 adaptive vs. fixed `self.speed = 4.0` (exact base truth; zero bad-prior confound) × original vs. `fast_player` (`PLAYER_STEP_SIZE: 1→2`), logging `self.speed` trajectory, 1-step DP prediction error, and return.
