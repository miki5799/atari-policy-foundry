# Montezuma's Revenge Phase-Calibration Ablation & >1M Arm-D Discovery Reconstruction (8 December 2026)

**Scope:** Controlled causal ablation of the autonomously discovered latent laser-clock calibration mechanism in `apf6-montezumarevenge-d-20261207-a01` (`83469650ffdc`, `537` LOC, `1,326,090.0` 20-seed mean), paired with stage-by-stage discovery-process reconstructions of both >1M `gpt-6.1-sol` Arm-D policies (`Donkey Kong D` `294dc54ecf56`, `1,373,505.0`; `Montezuma's Revenge D` `83469650ffdc`, `1,326,090.0`). Complements [p0-mechanism-verification-20261208](../../analyses/p0-mechanism-verification-20261208/README.md) and [p1-mechanism-interventions-20261208](../p1-mechanism-interventions-20261208/README.md).

All ablation runs executed in isolated diagnostic processes (`jaxtari-v1`, `sticky_probability=0.0`, one `Runtime` per process), leaving `.runs/` and `.local/jaxatari/run-registry.json` untouched.

---

## 1. Causal Ablation of Discovered Phase Calibration (`Montezuma's Revenge D`)

### Intervention

In the frozen policy (`apf6-montezumarevenge-d-20261207-a01`, SHA-256 `83469650ffdcac40d2411089d3f907c1daf1eb7470ab001f3e40a95daa58fac4`, lines 17–18), the learner infers the initial startup-NOOP temporal offset from the starting chamber's patrolling Skull coordinate `x_sk` at step `0`:

```python
if self.offset is None: self.offset = 4*(90 - (sk if sk is not None else 85))
phase = (self.offset + o['episode_step']*4) % 128
```

We disable **only** this single observation-inference assignment (leaving all other 536 lines identical):

- **Original controller:** $\phi = (4(90 - x_{\text{sk}}) + 4t) \bmod 128$ (infers initial timing offset online from step-0 observation).
- **Ablated controller (`c = 20`):** $\phi = (20 + 4t) \bmod 128$ (uses the fixed, calibrated reference offset `c = 20` corresponding to `seed = 0`, `noop = 20`, `x_sk = 85`—the exact fallback already hardcoded on line 17).

### Results Across Three Phase-Variation Protocols

| Protocol | Horizon | Condition | Mean Return | 1st `keylaser` Clean | Laser Rooms Crossed | Laser-Gate Sprints | Laser Deaths |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| **Native NOOP `0–30`** (`n = 31`) | `6,000` dec (`24k` fr) | **Original** | **`51,500.0`** | **`31 / 31`** | **`216 / 231`** | **`986`** | **`0`** |
| **Native NOOP `0–30`** (`n = 31`) | `6,000` dec (`24k` fr) | **Ablated (`c = 20`)** | `29,567.7` | `17 / 31` | `116 / 138` | `594` | `46` |
| **Full 128-frame cycle** (`0, 4, …, 124`, `n = 32`) | `6,000` dec (`24k` fr) | **Original** | **`51,812.5`** | **`32 / 32`** | **`213 / 224`** | **`992`** | **`0`** |
| **Full 128-frame cycle** (`0, 4, …, 124`, `n = 32`) | `6,000` dec (`24k` fr) | **Ablated (`c = 20`)** | `7,281.2` | `4 / 32` | `27 / 56` | `236` | `101` |
| **Held-out 20 Eval Seeds** (`100010296–100010315`) | `27,000` dec (`108k` fr) | **Original** | **`188,700.0`** | **`20 / 20`** | **`640 / 645`** | **`2,889`** | **`0`** |
| **Held-out 20 Eval Seeds** (`100010296–100010315`) | `27,000` dec (`108k` fr) | **Ablated (`c = 20`)** | `139,985.0` | `15 / 20` | `480 / 488` | `2,186` | `15` |

*Notes:* Uncompleted rooms in the denominator on passing runs reflect episodes reaching the decision cap mid-crossing (zero laser deaths). All `20/20` Original returns at `27,000` decisions match the independent Colab `108,000`-frame checkpoint returns (`188,700.0` mean, range `176,900–198,300`) bit-for-bit. The full 128-frame cycle advances `k ∈ {0..31}` NOOP decisions from a verified `noop = 0` reset (`seed = 43`, confirmed state-equivalent to native `4k`-frame NOOP resets at `k = 5` vs. `seed = 0`).

![Causal ablation of discovered skull-phase calibration in Montezuma's Revenge](figures/montezuma_phase_ablation.png)

### Verified Environmental Mechanism

1. **Unobserved 128-frame laser clock (`jax_montezumarevenge.py`, `L255, L435, L1805–L1812`):** `laser_cycle` initializes to `31` and increments modulo `128` each native frame; beams are lethal for `laser_cycle ∈ [0, 92)` and off for `[92, 128)` (`36` frames = `9` decisions). Lasers are absent from the semantic object observation.
2. **Skull-to-clock coupling:** Over `0–128` startup NOOP frames, the starting chamber's patrolling Skull moves monotonically left from `x_sk = 90` (`−1 px` every `4` frames, reaching `x_sk = 58` at frame `128`). Thus `4*(90 - x_sk)` recovers `noop_native_frames (mod 128)` to within `{-3, -2, -1, 0}` frames across the entire `128`-frame period. Waiting for `phase == 64` releases every sprint in `keylaser` (`L151–L160`) and `darklaser` (`L261`) at `laser_cycle = (31 + 64 + (noop - offset)) % 128 ∈ {92, 93, 94, 95}`—the exact opening of the `36`-frame off-window.
3. **Sharp failure boundary under fixed `c = 20`:** Fixing `c = 20` shifts sprint release to `laser_cycle = (75 + noop) % 128`. Whenever `noop ≤ 13` (`14/31` = `45.2%` of Atari `NOOP[0, 30]`; `5/20` held-out eval seeds: `noop ∈ {1, 3, 7, 12, 12}`) or `noop ≥ 32`, Mario enters `keylaser` while the beams are active, suffers `1–4` laser deaths, and stalls at `500–600` points. Across the full `128`-frame period, only `4/32` (`12.5%`) of initial phases (`16, 20, 24, 28`, with `28` already suffering `1` laser death by step `6,000`) cross cleanly. Any other fixed `c` simply translates this narrow `~16`-frame resonance window around the `128`-frame circle.

---

## 2. Discovery-Process Reconstruction of Both >1M Arm-D Policies

Reconstructed from each run's full transcript (`private/radix-transcript.jsonl.gz`), candidate snapshots (`private/candidates/`), and workspace tools (`capsule/`). Both runs illustrate the same three-stage arc: **failed naive navigation → checkpoint-isolated probing and structural pivot into a zero-death infinite loop → late-stage scoring-rate optimization**.

### 2.1 Donkey Kong D (`apf6-donkeykong-d-20261207-a01`, `294dc54ecf56`, `1,373,505.0`, 109 tool calls, 28 candidates)

**Score trajectory (train/val):** `0` (`basic.py`) → `550` → `5,100` → `11,000` (`v4.py`) → `21,400` (`hammer5.py`) → `7,900` (`column1.py`) → **`48,600` (6k) / `166,400` (20k)** (`column3.py`) → **`55,400` (6k) / `284,700` (30k, 2/2 lives)** (`policy.py`).

| Phase | What the learner initially got wrong | Evidence acquired | How the program changed |
| :--- | :--- | :--- | :--- |
| **1. Stage 1 climbing (`0 → 5,100`)** | Wrote a 32-line ladder climber (`basic.py`) with guessed ladder x-coordinates (`[105,77,85,97,105,73,66]`), no barrel jumping, and a top-ladder stop at `y = 20` (3 px below Pauline). Scored `0.0` across 3 candidates. | Inspected `reports.history_rows` around deaths and cloned checkpoint `floor4` (step 163) to probe jump timings. Measured barrel speed (`±2 px/step`) vs. Mario (`1.34 px/step`)—barrels overtake Mario from behind—and Pauline's rescue height (`y = 17`). | Added sloped girder height model `fy(f, x)`, relative-velocity jump trigger (`abs(dx) <= 7 + abs(rel)*3.1`, jumping toward approaching barrels), upper-landing ladder lookahead, and `desty` `20 → 17` (`400 → 5,100`, unlocking Stage 2). |
| **2. Stage 2 zig-zag (`5.1k → 11k`) & Hammer (`→ 21.4k`)** | Reused Stage 1 zig-zag climbing (`[39, 115, 39, 115]`) on the Rivets board, walking into fireballs or getting trapped on outer ledges after cutting rivets (`10.2k` natural game-over across all 8 train seeds). Added Stage 1 floor-4 hammer pickup (`x = 39`, `+800`/barrel), but still died on Stage 2 or under dropping barrels (`21.4k` max). | Trajectory inspection of Stage 2 fireball deaths and Stage 1 floor-4 barrel drops (`y = 52 → 73` at `x = 106`). | Added `approachhold` (wait at `x = 89` while barrels drop onto the top-right ladder) and abandoned zig-zagging on Stage 2. |
| **3. Breakthrough: Column-by-column Rivets (`7.9k → 48.6k` cap)** | Rewrote Stage 2 as `rivet()` (`column1.py`), climbing the left outer column (`x = 39`) floor-by-floor to cut all 4 left rivets before crossing to `x = 115`. First two tries (`column1/2`) died at `7,900`: Mario walked back into the gap he just cut and stalled descending the ladder. | Cloned Rivets-ladder checkpoints to probe jump-back arcs and ladder-descent stalls. | Added an immediate 8-step jump back over the cut gap (`self.rj = 8; return 12/11`) and descent stall recovery (`rstall >= 4` nudge). In `column3.py`, Stage 2 became a zero-death clear: `7,900 → 48,600` (6k) and `166,400` (20k) with 0 lives lost. |
| **4. Rate optimization (`48.6k → 55.4k` at 6k, `284.7k` at 30k)** | Reward-stream inspection (step 95) showed `robust48600.py` smashed only 1 barrel per hammer (`tx = 89`) and waited conservatively on Stage 2 ladders (`55 <= x <= 100`). Over-widening the fireball window to `[40, 108]` (`aggressive.py`) caused a death at step 2072 (`20k`). | Printed `reward >= 800` events and diagnosed the `aggressive.py` death via `history_rows`. | Held hammer at `tx = 65` on `round >= 1` (smashing 3 barrels = `+2,400`/cycle), kept `tx = 89` on `round == 0` for fast start, and reverted fireball gates to safe `[48, 108]` / `[44, 107]` bounds (`L50–L150`). |

### 2.2 Montezuma's Revenge D (`apf6-montezumarevenge-d-20261207-a01`, `83469650ffdc`, `1,326,090.0`, 255 tool calls, 18 candidates)

**Score trajectory (train/val):** `500` (`baseline500.py`) → `2,500` (`baseline2500.py`) → `3,600` (`baseline3600.py`) → `4,600` → `17,500` (`baseline17500.py`, Level 1 clear) → `33,600` (6k, `baseline_infinite3300.py`, infinite loop) → **`62,400` (8k) / `146,700` (20k)** (`policy.py`).

| Phase | What the learner initially got wrong | Evidence acquired | How the program changed |
| :--- | :--- | :--- | :--- |
| **1. Starting room & sword (`0 → 500`)** | Early manual stepping (`dev.py`) fell off the rope, died to the patrolling skull, and mis-timed jumping off the rope to the upper ledge; first policy (`500` pts) oscillated in the sword room. | Cloned checkpoints at the central ladder bottom, rope, and floor (`dev.py`, `inspect.py`) to map jump arcs and room transitions. | Built a room-indexed FSM (`self.room`, `self.stage`, `self.queue`) with reactive skull-distance jumping (`d <= 14`) to grab the key, unlock the right door, and collect the sword. |
| **2. Hidden global laser clock (`500 → 3,600`)** | Synthesized an open-loop action plan (`KEY_PLAN`) for `keylaser` via `dfs_laser.py` (checkpoint DFS mod 32 steps) on `seed = 0`. When evaluated across seeds (`beforeclock.py`), it passed `seed = 0` (`2,600`) but died in `keylaser` on `seeds 1–3` (`2,500`) because startup NOOPs shifted the unobserved 128-frame laser clock. | Compared step-0 observations across training seeds and noticed starting-room `Skull.x` shifts by `−1 px / 4 frames` from `90`, encoding the startup NOOP offset. | Replaced open-loop laser plans with online calibration (`L17–L18`: `self.offset = 4*(90-sk)`, `phase = (self.offset + step*4) % 128`, waiting for `phase == 64` before every laser sprint) and synchronized disappearing floors (`snake1`) on `'Platform' in cats` transitions. |
| **3. Full Level 1 clear (`4.6k → 17.5k`)** | Needed to traverse dark lower rooms, `darklaser`, amulet, keys, and doors. | Reused `dfs_laser.py` (`darklaser_plan.txt`) and room-by-room checkpoint probing to map the full Level 1 route. | Expanded the FSM (`196 → 367` LOC in `baseline17500.py`) to reach the Level 1 Treasure Room (`17,500` across all 8 train seeds). |
| **4. Multi-level adaptation & infinite loop (`17.5k → 33.6k` at 6k)** | After clearing Level 1, the policy died on Level 2 and again on Level 3: higher levels accelerate skulls, alter layouts (`rightkey2`, `level2laser_plan.txt`), darken rooms, and swap/double enemies (snakes in `skulls`, spider in `sword`, twin skulls in `leftskulls`/`twosnakes_left`). | Probed Levels 2–3 from cloned checkpoints (`run_from.py`) and wrote `dfs_skull.py` (period-120 DFS) to solve the Level 3 twin-skull chambers (`twin3_plan.txt`, `twin3back_plan.txt`). | Added `self.level += 1`, level-scaled skull jump lead (`gap = 13 / 16 / 22` for L0 / L1 / L2+), and `self.level >= 2` room branches (`ropekey3`, `leftsnake_back3`, `spiderreturn3`). Because Level 4+ repeats Level 3's enemy layout, `baseline_infinite3300.py` (`535` LOC) achieved a zero-death infinite pyramid loop. |
| **5. Treasure room grid search (`33.6k → 62.4k` at 8k, `146.7k` at 20k)** | In the timed ~214-decision Treasure Room at the end of each level, `before_treasure.py` held left (`return 4`), leaving most gems uncollected. | Cloned a Treasure Room entrance checkpoint and ran `treasure_search.py` (16-line grid search over sweep parameters `f, r, l, m` across 214 steps). | Added a 1-line optimized zig-zag sweep (`L530–L533`: `([12]*6+[4])*12 + (([11]*6+[3])*5 + ([12]*6+[4])*5)*4`), nearly doubling per-level yield (`33.6k` in 6k → `62.4k` in 8k → `1.33M` at 800k cap). |

### Shared Discovery Pattern

1. **Checkpoints (`clone`/`restore`) as an experimental apparatus:** Both learners wrote throwaway Python scripts (`explore.py`, `dev.py`, `dfs_laser.py`, `dfs_skull.py`, `treasure_search.py`) atop `lab.request` to isolate and solve single subproblems in seconds before integrating them into `policy.py`.
2. **Structural pivots over parameter tuning:** Reaching >1M required architectural rewrites (Donkey Kong's outer-column `rivet()` FSM: `7.9k → 48.6k`; Montezuma's Skull-calibrated `phase % 128` clock and level-indexed FSM: `2.6k → 17.5k → infinite`).
3. **Reliability before farming:** Both runs secured a zero-death infinite loop verified over 20k–30k decisions and validation folds before spending the final 10–20% of budget on score-rate multipliers (hammer barrel-smashing at `tx = 65`; grid-searched treasure-room sweep).

---

## 3. Reproduction & Files

- **Ablation runner:** [run_ablation.py](run_ablation.py)
  - Sweeps (`0–30` native NOOPs & full `128`-frame cycle, 6k dec): `.venv/bin/python -B research/jaxatari/evaluations/montezuma-phase-ablation-20261208/run_ablation.py sweeps`
  - Held-out 20 eval seeds (27k dec / 108k frames): `.venv/bin/python -B research/jaxatari/evaluations/montezuma-phase-ablation-20261208/run_ablation.py eval20 27000`
- **Figure renderer:** [plot_ablation.py](plot_ablation.py) → [figures/montezuma_phase_ablation.png](figures/montezuma_phase_ablation.png), [figures/montezuma_phase_ablation.pdf](figures/montezuma_phase_ablation.pdf)
- **Raw results:** [phase_sweeps_6k.json](phase_sweeps_6k.json), [eval20_27000.json](eval20_27000.json)
