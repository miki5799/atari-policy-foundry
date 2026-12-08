# P1 Mechanism-Level Interventions & Robustness Controls (8 December 2026)

**Scope:** Controlled world × mechanism interventions and sticky-action robustness evaluations following [p0-mechanism-verification-20261208](../../analyses/p0-mechanism-verification-20261208/README.md) and Issue #85 (`v0.2`). All researcher-edited derivatives were executed in isolated diagnostic subprocesses (one `Runtime` per process, paired disjoint diagnostic seeds `200000101+`, leaving `.runs/` and `.local/jaxatari/run-registry.json` untouched). Full per-episode metrics are archived in [RESULTS.json](RESULTS.json).

---

## 1. Seaquest 1-Line Predicate Repair (`s1-b1-seaquest-free-20261116-a02`, `ee5d66ed6b4c`)

**Intervention:** Single-clause edit at line 30 replacing `if y <= 46 and oxygen > self.last_oxygen:` with `if y <= 46 and (oxygen > self.last_oxygen or oxygen >= 64):`. Evaluated on 20 paired seeds (`200002001–200002020`, `cap_frames=108,000`, `sticky=0.0`) under both the policy's original training simulator (`jaxatari`) and current `jaxtari-v1`.

| Simulator | Variant | Environment | Mean ± SD | Median `[Min..Max]` | Outcomes | `returning=True` | `y <= 46` |
|---|---|---|---:|---:|---|---:|---:|
| `jaxatari` *(orig)* | Original | Base | `177,641.5 ± 26,515` | `183,010 [127,810..211,360]` | 20 `game_over` | 12.1% | 17.1% |
| `jaxatari` *(orig)* | **1-Line Fix** | Base | **`177,641.5 ± 26,515`** *(20/20 bit-identical)* | `183,010 [127,810..211,360]` | 20 `game_over` | 12.1% | 17.1% |
| `jaxatari` *(orig)* | Original | `unlimited_oxygen` | **`1,787.0 ± 39.6`** | `1,770 [1,750..1,890]` | **20 `cap_reached`** | **98.5%** | **98.4%** |
| `jaxatari` *(orig)* | **1-Line Fix** | `unlimited_oxygen` | **`266,892.0 ± 58,253`** *(20/20 wins, **149×**)* | `271,095 [61,480..365,250]` | 20 `game_over` | **2.9%** | **9.5%** |
| `jaxtari-v1` | Original | Base | `14,340.0 ± 4,796` | `14,145 [6,280..23,540]` | 20 `game_over` | 2.6% | 6.7% |
| `jaxtari-v1` | **1-Line Fix** | Base | **`14,340.0 ± 4,796`** *(20/20 bit-identical)* | `14,145 [6,280..23,540]` | 20 `game_over` | 2.6% | 6.7% |
| `jaxtari-v1` | Original | `unlimited_oxygen` | **`1,896.0 ± 10.5`** | `1,900 [1,880..1,920]` | **20 `cap_reached`** | **98.0%** | **98.0%** |
| `jaxtari-v1` | **1-Line Fix** | `unlimited_oxygen` | **`125,373.0 ± 21,004`** *(20/20 wins, **66×**)* | `124,065 [100,140..188,260]` | 20 `cap_reached` | **0.9%** | **1.1%** |

**Finding:** Eliminating the proxy-signal latch is **bit-identical on 20/20 base seeds** while restoring `unlimited_oxygen` return **149×** on `jaxatari` (`+50.2%` above base) and **66×** on `jaxtari-v1`, cutting `returning=True` lockup from `98.0–98.5%` to `0.9–2.9%`.

---

## 2. Enduro B × `snow` Mechanism-Freezing 2×2 (`apf6t-enduro-b-20261204-a01`, `0d3d6cea18f2`)

**Intervention:** Freeze `self.steer` and `self.drift` EMA updates (`L128–L137`) at (a) dry-road calibrated medians (`steer=5.15, drift=0.09`, measured independently on 5 non-eval calibration seeds `200000101–200000105`, mean `781.0`) and (b) initial prior (`steer=2.00, drift=0.50`). Evaluated on 20 paired seeds (`200001001–200001020`, `cap_frames=800,000`, `jaxtari-v1`).

| Controller | Environment | Mean ± SD | Median `[Min..Max]` | `self.steer` Mean | Spin-Out Rate | Pass Day 2 (`≥1k`) |
|---|---|---:|---:|---:|---:|---:|
| **Adaptive** (online `steer`, `drift`) | Original | **`1,095.8 ± 319.6`** | `1,094 [493..1,389]` | `5.15` | 4.03% | 15/20 |
| **Fixed-Calibrated** (`5.15`, `0.09`) | Original | `1,049.9 ± 279.7` | `1,075 [496..1,383]` | `5.15` | 4.01% | 14/20 |
| **Fixed-Initial** (`2.00`, `0.50`) | Original | `466.1 ± 8.5` | `469 [443..476]` | `2.00` | 7.35% | 0/20 |
| **Adaptive** (online `steer`, `drift`) | **`snow`** | **`519.0 ± 134.2`** | `495 [466..1,087]` | **`2.81`** | **5.17%** | **1/20** |
| **Fixed-Calibrated** (`5.15`, `0.09`) | **`snow`** | **`936.9 ± 265.4`** | `1,083 [483..1,098]` | `5.15` | **4.08%** | **15/20** |
| **Fixed-Initial** (`2.00`, `0.50`) | **`snow`** | `633.2 ± 268.9` | `489 [466..1,090]` | `2.00` | 5.19% | 5/20 |

- **Paired contrasts (`n=20`):**
  - *Calibration benefit (Original, Adaptive − Fixed-Initial):* **`+629.7`** (`20/20` wins).
  - *Original nominal overhead (Original, Adaptive − Fixed-Calibrated):* `+45.9` (`13/20` wins).
  - *Adaptation reversal under `snow` (Snow, Adaptive − Fixed-Calibrated):* **`−417.9`** (**Fixed-Calibrated wins 17/20 paired seeds**; Adaptive wins 2/20).
- **Verified mechanism:** `self.steer` accurately tracks slippery snow physics (`5.15 → 2.81`, dipping to `0.80`), **yet hurts control** because `tmove = abs(cp - p_c) / self.steer` (`L176`, with `W_MOVE = 1.0` tuned around dry-road `steer ≈ 5.15`) inflates lateral-dodge cost 2×–6×, causing timid lane changes and higher spin-out rates (`5.17%` vs. `4.08%`). **Accurate online system identification is not sufficient for adaptive competence when downstream heuristic weights are co-tuned to the nominal regime.**

---

## 3. Phoenix L0 × `fast_player` 2×2 Causal Intervention (`apf6-phoenix-l0-20261207-a01`, `502572c63651`)

**Intervention:** Freeze `self.speed` at its exact base-calibrated initial value `4.0` (removing only `L581–L582`; all other mechanisms unchanged). Evaluated at `cap_frames=24,000` (6,000 decisions, `jaxtari-v1`, `sticky=0.0`, `noops ∈ [0, 30]`) under Original (`PLAYER_STEP_SIZE=1`, `4 px/dec`) vs. `fast_player` (`PLAYER_STEP_SIZE=2`, `8 px/dec`) in two pre-separated tranches: an initial **4-seed pilot** (`200004001–200004004`) followed by **16 independent confirmation seeds** (`200004005–200004020`), yielding a complete **20-seed (80-episode) paired 2×2 panel**.

### 3a. Initial Pilot (`n = 4`, seeds `200004001–200004004`)

| Controller | Environment | Mean ± SD | Median `[Min..Max]` | Cap Survival | Final `self.speed` | 1-Step Pred Error | Total Deaths |
|---|---|---:|---:|---:|---:|---:|---:|
| **Adaptive** | Original (`4 px/dec`) | `66,477.5 ± 1,675` | `66,435 [64,470..68,570]` | `4/4` | `4.00` | `0.346 px` | 3 |
| **Fixed `4.0`** | Original (`4 px/dec`) | `67,925.0 ± 1,912` | `68,300 [65,450..69,650]` | `4/4` | `4.00` | `0.239 px` | 2 |
| **Adaptive** | **`fast_player` (`8 px/dec`)** | **`76,812.5 ± 5,377`** | `79,415 [68,750..79,670]` | **`3/4`** | **`7.06`** *(hits `7.9998` by step 18)* | **`0.698 px`** | 15 |
| **Fixed `4.0`** | **`fast_player` (`8 px/dec`)** | **`63,052.5 ± 19,469`** | `65,450 [40,710..80,600]` | **`2/4`** | `4.00` | **`1.818 px`** | 13 |

### 3b. Confirmation Panel (`n = 16`, seeds `200004005–200004020`)

| Controller | Environment | Mean ± SD | Median `[Min..Max]` | Cap Survival | Final `self.speed` | 1-Step Pred Error | Total Deaths |
|---|---|---:|---:|---:|---:|---:|---:|
| **Adaptive** | Original (`4 px/dec`) | `66,296.9 ± 2,940` | `66,665 [56,300..69,200]` | `16/16` | `3.97` | `0.338 px` | 7 |
| **Fixed `4.0`** | Original (`4 px/dec`) | `66,148.8 ± 1,187` | `66,270 [63,800..68,040]` | `16/16` | `4.00` | `0.240 px` | 17 |
| **Adaptive** | **`fast_player` (`8 px/dec`)** | **`75,268.1 ± 12,641`** | `79,695 [38,310..83,460]` | **`12/16`** | **`7.33`** | **`0.718 px`** | **40** |
| **Fixed `4.0`** | **`fast_player` (`8 px/dec`)** | **`53,580.0 ± 21,173`** | `49,965 [9,980..78,070]` | **`5/16`** | `4.00` | **`1.785 px`** | **56** |

### 3c. Combined Panel (`n = 20`, seeds `200004001–200004020`, 80 episodes) & Paired Contrasts

| Controller | Environment | Mean ± SD | Median `[Min..Max]` | Cap Survival | Final `self.speed` | 1-Step Pred Error | Total Deaths |
|---|---|---:|---:|---:|---:|---:|---:|
| **Adaptive** (`R₁`) | Original (`4 px/dec`) | `66,333.0 ± 2,697` | `66,435 [56,300..69,200]` | `20/20` | `3.98` | `0.339 px` | 10 |
| **Fixed `4.0`** (`R₃`) | Original (`4 px/dec`) | `66,504.0 ± 1,490` | `66,540 [63,800..69,650]` | `20/20` | `4.00` | `0.240 px` | 19 |
| **Adaptive** (`R₂`) | **`fast_player` (`8 px/dec`)** | **`75,577.0 ± 11,450`** | **`79,670 [38,310..83,460]`** | **`15/20`** | **`7.27`** | **`0.714 px`** | **55** |
| **Fixed `4.0`** (`R₄`) | **`fast_player` (`8 px/dec`)** | **`55,474.5 ± 20,710`** | **`51,515 [9,980..80,600]`** | **`7/20`** | `4.00` | **`1.791 px`** | **69** |

| Split | `R₁ − R₃` (Normal) | `R₂ − R₄` (`fast_player`) | Causal DiD `(R₂ − R₄) − (R₁ − R₃)` | Bootstrap 95% CI (DiD) | DiD `> 0` | Two-Sided Perm `p` (DiD) |
|---|---:|---:|---:|---|---:|---:|
| **Pilot (`n=4`)** | `−1,447.5` (`p=0.500`) | `+13,760.0` (`3/4 > 0`) | **`+15,207.5`** | `[+1,155, +33,230]` | **`4/4`** | `0.12416` |
| **Confirmation (`n=16`)** | `+148.1` (`p=0.933`) | **`+21,688.1`** (`15/16 > 0`, `p=0.00132`) | **`+21,540.0`** | **`[+10,819, +32,700]`** | **`15/16`** | **`0.00142`** |
| **Combined (`n=20`)** | `−171.0` (`p=0.846`) | **`+20,102.5`** (`18/20 > 0`, `p=0.00032`) | **`+20,273.5`** | **`[+11,201, +29,828]`** | **`19/20`** | **`0.00034`** |

- **Mechanistic contrast with Enduro B (causal double dissociation):** Because `self.speed` directly parameterizes forward kinematics (`x ± self.speed`) inside Phoenix L0's 18-step DP (`_plan`, `_short_risk`, shot lead), online convergence cuts 1-step prediction error **2.5×** (`1.791 → 0.714 px`), more than doubles 24k-frame survival (`7/20 → 15/20`), and converts a `−16.6%` speed-shift drop into a `+13.9%` gain (`19/20` seeds positive DiD, `p = 0.00034`). Paired with Enduro B × `snow` (`DiD = −463.8`, `p = 0.0118`), this establishes that accurate online system identification is necessary but not sufficient for adaptive competence: it helps when driving a physically grounded forward model and backfires when scaling a nominally co-tuned heuristic penalty.

---

## 4. Sticky-Action Robustness Controls (`Donkey Kong D` & `Montezuma's Revenge D`)

Evaluated on 20 seeds (`200003001–200003020`, `cap_frames=108,000`, `jaxtari-v1`), compared against each policy's existing `p=0.00` 108k-frame checkpoint mean (`255,305.0` for DK D; `188,700.0` for MR D).

| Policy (`sha256[:12]`) | `p_sticky` | Mean ± SD | Median `[Min..Max]` | Retention vs. `p=0` | Outcomes |
|---|---:|---:|---:|---:|---|
| **Donkey Kong D** (`294dc54ecf56`) | `0.00` *(ref)* | `255,305.0` | `255,200 [255,200..255,900]` | `100.0%` | 20 active at 108k |
| **Donkey Kong D** (`294dc54ecf56`) | **`0.05`** | **`246,550.0 ± 10,161`** | `249,250 [212,100..255,900]` | **`96.6%`** | 16 `cap_reached`, 4 `game_over` |
| **Donkey Kong D** (`294dc54ecf56`) | **`0.25`** | **`72,950.0 ± 36,882`** | `70,700 [12,100..151,800]` | **`28.6%`** | 20 `game_over` |
| **Montezuma D** (`83469650ffdc`) | `0.00` *(ref)* | `188,700.0` | `[176,900..198,300]` | `100.0%` | 20 active at 108k |
| **Montezuma D** (`83469650ffdc`) | **`0.05`** | **`11,255.0 ± 17,651`** | `5,600 [600..74,100]` | **`6.0%`** | 13 `cap_reached`, 7 `game_over` |
| **Montezuma D** (`83469650ffdc`) | **`0.25`** | **`3,635.0 ± 1,827`** | `4,600 [0..7,100]` | **`1.9%`** | 7 `cap_reached`, 13 `game_over` |

**Finding:** A **16× retention gap at `p=0.05`** (`96.6%` vs. `6.0%`) and **15× gap at `p=0.25`** (`28.6%` vs. `1.9%`) separates Donkey Kong D's closed-loop reactive control from Montezuma D's multi-step open-loop room macros (`self.seq`), while Montezuma D still clears early rooms (`3.6k–11.3k`) rather than collapsing to zero.

---

## 5. Montezuma's Revenge Phase-Calibration Causal Ablation

See [montezuma-phase-ablation-20261208](../montezuma-phase-ablation-20261208/README.md) for the single-line ablation of `apf6-montezumarevenge-d-20261207-a01`'s step-0 Skull-to-laser-clock calibration (`L17`: `self.offset = 4*(90 - sk)` → fixed `c = 20`), showing `31/31` vs. `17/31` clean first `keylaser` crossings across Atari `NOOP[0, 30]` (`51.5k` vs. `29.6k`, 6k dec), `32/32` vs. `4/32` across the full `128`-frame period (`51.8k` vs. `7.3k`, `0` vs. `101` laser deaths), and `188.7k` (`20/20`) vs. `140.0k` (`15/20`) on the 20 held-out 108k-frame evaluation seeds.
