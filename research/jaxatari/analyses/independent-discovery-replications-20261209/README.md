# Independent Discovery Replications: Reproducibility, Divergent Competence, and Compositional Bottlenecks

**Date:** 2026-12-09  
**Cohort:** 20 independent `gpt-6.1-sol` (`xhigh`) learners on `jaxtari-v1` (`radix`, `siwc-responses-ws-v3`, `≤1M` native learning frames for feedback arms, 0 frames for `L0`): 6 prior baseline runs + 14 newly launched independent replicates (`Montezuma D×2, B×2`; `Donkey Kong D×1, B×1`; `Frostbite D×2`; `Asterix L0×3`; `Phoenix L0×3`). All new learners ran with zero access to prior policies, transcripts, or analyses.  
**Related records:** [p0-mechanism-verification-20261208](../p0-mechanism-verification-20261208/README.md), [montezuma-phase-ablation-20261208](../../evaluations/montezuma-phase-ablation-20261208/README.md), [p1-mechanism-interventions-20261208](../../evaluations/p1-mechanism-interventions-20261208/README.md), [matched-protocol-baselines-20261208](../matched-protocol-baselines-20261208/README.md), [l0-policy-mechanisms-20261208](../l0-policy-mechanisms-20261208/README.md).

---

## Executive Narrative Refinement

Earlier case studies established that a single `gpt-6.1-sol` learner can discover subtle environmental mechanisms (such as Montezuma's hidden laser phase) and synthesize million-point controllers, leaving open whether those results were rare lucky draws or reproducible capabilities. This fixed multi-replicate cohort resolves that ambiguity and refines the project's central narrative in four ways:

1. **Mechanistic discovery is reproducible — steady-state loop closure is the bottleneck.** In Montezuma's Revenge, **6/6 independent learners** (all 3 `D` runs and all 3 `B` runs) independently discovered observation-dependent skull-clock laser phase calibration. Interactive checkpoints (`D`) were not even required for that discovery. What separated `Original D` (`1.33M`) from all four new replicates (`35.0k–64.5k`) was a **compounding compositional and search-efficiency bottleneck** across levels (`L1 → L2 → L3+`): `Original D` built reusable multi-step BFS/DFS checkpoint solvers and closed the L3+ steady-state loop under budget (`983k/1M` frames), whereas all four new replicates spent `99.98%–100.00%` of the 1M-frame budget on manual 1D delay sweeps or full-episode re-runs and submitted untested final edits before closing the loop.
2. **Open-ended synthesis discovers multiple computational routes to competence.** In Donkey Kong, `D rep2` (`523.7k`; **outscoring `Original D` at 108k frames: `291.7k` vs. `255.3k`**) did *not* rediscover `Original D`'s outer-column sweep (`1.37M`). Instead, the three independent learners (`Original D`, `D rep2`, `B rep1` `242.4k`) synthesized **three distinct macro-architectures** (outer-column two-sweep vs. 22-step branching barrel-reachability planner + full-width zig-zag + L2 hammer vs. Stage-3 fireball jump-farming + sub-pixel pit simulator).
3. **Frostbite provides the strongest quantitative replication and a second mechanistic-discovery case — plus a sharp lesson on adaptation vs. control.** All three independent `D` learners achieved strong competence (`241.6k`, `326.1k`, `457.9k`; mean **341,854**) and built quantitative physics-discovery scripts (`icecheck.py`, `fitmotion.py`, `samples.py`, door-hitbox sweeps). Notably, `D rep3` (`457.9k`) won by **replacing** noisy online speed estimation with an exact discovered closed-form period-7 sawtooth speed law + 1,360-state BFS/DP row planner, whereas `D rep2` built the richest physics-identification suite (95.5% `<1 px` split-ice oscillation model) yet scored lowest (`241.6k`) because an over-constrained 3.2-px high-speed lattice gate deadlocked on levels 43–48 — paralleling `Enduro B`'s lesson that accurate identification does not guarantee superior control.
4. **Zero-shot adaptive MPC is reproducible in locally identifiable games.** Independent `L0` draws show **4/4 architectural convergence** on online kinematics calibration + forward-model planning in both Asterix (`rep2` 108k checkpoint `516.6k` = 86.2% of `Original`'s `599.1k`, `n=20`) and Phoenix (`4/4` online `self.speed` / laser / wall / bat-wing / shield calibration; `rep2` full 20-seed mean `245.5k`).

Together, these replications replace a binary "interaction vs. zero-shot" framing with a **three-regime empirical taxonomy**:
- **Locally identifiable continuous control (`Asterix`, `Phoenix`):** Zero-shot `L0` reproducibly synthesizes online kinematics identification + forward-model MPC without environment interaction.
- **Physics-identifiable / scaling-constrained control (`Frostbite`, `Donkey Kong`):** Feedback learners reproducibly reach high competence via divergent architectures and quantitative physics/geometry experiments; plateaus are governed by high-level physical scaling regimes.
- **Compositionally constrained long-horizon control (`Montezuma's Revenge`):** Even subtle latent-state regularities are reproducibly discovered (`6/6`, including `B`), but closing multi-level loops under a fixed interaction budget requires automated multi-step search over checkpoints rather than manual local sweeps.

---

## 1. Cohort Inventory & Evaluation Summary

All evaluations use 20 fresh held-out seeds (`800k`-frame cap, `sticky=0.0`, Atari `NOOP[0,30]`). `ck108` is the 20-seed mean at the 108,000-frame checkpoint.

| Game & Arm | Run ID (`policy.py` `sha256[:12]`, LOC) | 800k Mean (`N=20`) | Range `[min, max]` | `ck108` Mean | Episode Ends |
|---|---|---:|---|---:|---|
| **Montezuma D** (orig) | `apf6-montezumarevenge-d-20261207-a01` (`83469650ffdc`, 537) | **1,326,090.0** | `[1,296,100, 1,366,100]` | 188,700.0 | 20 cap |
| **Montezuma D** (rep2) | `apf6-montezumarevenge-d-20261209-rep2-a01` (`828bc748206a`, 706) | **64,460.0** | `[59,400, 70,000]` | 64,460.0 | 20 natural |
| **Montezuma D** (rep3) | `apf6-montezumarevenge-d-20261209-rep3-a01` (`cfa9cbaf7a24`, 1,037) | **44,450.0** | `[40,000, 47,000]` | 44,450.0 | 8 natural, 12 cap |
| **Montezuma B** (rep1) | `apf-ab-montezumarevenge-b-20261127-a01` (`a74be4ef50c5`, 854) | **29,400.0** | `[28,500, 29,500]` | 29,400.0 | 20 cap |
| **Montezuma B** (rep2) | `apf6-montezumarevenge-b-20261209-rep2-a01` (`1f6bbf9e2ea5`, 1,193) | **35,000.0** | `[35,000, 35,000]` | 35,000.0 | 20 natural |
| **Montezuma B** (rep3) | `apf6-montezumarevenge-b-20261209-rep3-a01` (`8c3632749c24`, 961) | **40,300.0** | `[35,000, 45,000]` | 40,300.0 | 20 cap |
| **Donkey Kong D** (orig) | `apf6-donkeykong-d-20261207-a01` (`294dc54ecf56`, 170) | **1,373,505.0** | `[1,373,400, 1,374,100]` | 255,305.0 | 20 natural |
| **Donkey Kong D** (rep2) | `apf6-donkeykong-d-20261209-rep2-a01` (`8af8b3b27c99`, 178) | **523,655.0** | `[523,500, 523,900]` | **291,705.0** | 20 natural |
| **Donkey Kong B** (rep1) | `apf6-donkeykong-b-20261209-rep1-a01` (`0532dcd87e3b`, 135) | **242,360.0** | `[242,300, 242,400]` | 242,360.0 | 20 natural |
| **Frostbite D** (orig) | `apf6-frostbite-d-20261207-a01` (`35783d46e27a`, 216) | **326,122.5** | `[210,000, 455,320]` | 324,509.0 | 20 natural |
| **Frostbite D** (rep2) | `apf6-frostbite-d-20261209-rep2-a01` (`2df300a9fd1d`, 302) | **241,573.0** | `[186,920, 266,250]` | 241,573.0 | 20 natural |
| **Frostbite D** (rep3) | `apf6-frostbite-d-20261209-rep3-a01` (`3f02ad9f63dd`, 260) | **457,866.5** | `[279,430, 557,870]` | 455,214.0 | 20 natural |
| **Asterix L0** (orig) | `apf6-asterix-l0-20261205-a01` (`e79b7c6909a8`, 550) | **4,869,595.0** | `[4,789,000, 4,952,000]` | 599,125.0 | 20 cap |
| **Asterix L0** (rep2) | `apf6-asterix-l0-20261209-rep2-a01` (`cfdf7039a4f7`, 546) | *provisional* (`~3.08M`)* | `[2,343,500, 3,377,000]`* | **516,640.0** (`20/20`) | stopped early* |
| **Asterix L0** (rep3/4) | `...-rep3-a01` (`8e3821ef4037`, 599) / `...-rep4-a01` (`e6e5437c166e`, 583) | *code-only*** | — | — | not evaluated |
| **Phoenix L0** (orig) | `apf6-phoenix-l0-20261207-a01` (`502572c63651`, 655) | *incomplete* (`552.7k` on `16/20`†) | `[240,300, 1,286,400]`† | *16/20* (`382.2k`†) | 16 natural, 4 unknown |
| **Phoenix L0** (rep2) | `apf6-phoenix-l0-20261209-rep2-a01` (`ef4fe146599f`, 589) | **245,493.0** | `[22,700, 462,120]` | 239,706.0 | 20 natural |
| **Phoenix L0** (rep3/4) | `...-rep3-a01` (`94df03ae0074`, 641) / `...-rep4-a01` (`7190e4cfc98b`, 594) | *code-only*** | — | — | not evaluated |

*\*`Asterix L0 rep2` was stopped after 6.5 h local execution (5 seeds timed out at 113k decisions under local CPU contention; 15 seeds reached 156k/200k decisions at `3.25M–3.38M`); all 20/20 seeds passed the 108,000-frame checkpoint cleanly (`516,640.0`, range `496.0k–531.7k`).*  
*\*\*Remaining 800k-cap `L0` evaluations (`rep3/4` Asterix & Phoenix) were intentionally halted due to multi-hour runtime cost; their frozen policies were audited at the source level.*  
*†Descriptive subset of the 16 completed episodes in `apf6-phoenix-l0-20261207-a01-eval` (4 episodes lacked terminal records); official paired 24k-cap evaluation of `502572c63651` is reported in [p1-mechanism-interventions-20261208](../../evaluations/p1-mechanism-interventions-20261208/README.md).*

---

## 2. Montezuma's Revenge: Mechanism Matrix & First Limiting Transitions

### 2.1 Six-Row Mechanism Matrix

| Mechanism | **B rep2** (`35,000`) | **B rep3** (`40,300`) | **D rep2** (`64,460`) | **D rep3** (`44,450`) | **Original D** (`1,326,090`) | *B rep1* (`29,400`) |
|---|---|---|---|---|---|---|
| **Observation-dependent laser calibration** | **Yes** — `offset=4*(90-sk['x'])-1.5` (`L19`) | **Yes** — `clock=4*(90-sk['x'])` (`L8–10`) | **Yes** — `clockoff=(85-sx)` (`L19`) | **Yes** — `phase=(90-Skull['x'])` (`L7–8`) | **Yes** — `offset=4*(90-sk)` (`L17–18`) | **Yes** — `startup=4*(90-sk['x'])` (`L16–18`) |
| **Checkpoint-based search** | No access (full-episode sweeps) | No access (full-episode sweeps) | **Yes** (15 scripts; 1D delay sweeps & rollouts) | **Yes** (9 scripts; 1D delay sweeps) | **Yes** (9 scripts; **multi-step BFS/DFS solvers**) | No access |
| **Level-dependent hazard handling** | L1 + partial L2; no L3 | L1 + partial L2; no L3 | Full L1 + L2; untested L3 patch | L1 + partial L2; no L3 | **Full L1 / L2 / L3+** | L1 + early L2 |
| **Complete level progression** | L1 + partial L2 | L1 + partial L2 | **Completes L1 & L2**, enters L3 | L1 + partial L2 | **L1, L2, L3+ steady state** | L1 + early L2 |
| **Repeatable level completion** | No | No | No (dies in L3) | No (halts/dies in L2) | **Yes** (20/20 to 800k cap) | No |
| **Treasure-room optimization** | **No** (`if r=='other': return 4`, `L1174`, 10k bonus only) | **Yes** (reactive + periodic sweep, `L941–957`) | **Yes** (reactive + blind sweep, `L689–703`) | **Yes** (reactive + blind sweep, `L746–765`) | **Yes** (checkpoint grid-searched macro, `L530–533`) | Partial |

### 2.2 Budget Allocation & First Limiting Transition Per Policy

All four new runs gained zero points after 108,000 frames (`ck108 == final` on 80/80 episodes), exhausted **99.98%–100.00%** of their 1M learning-frame budget (`999,833–999,999` frames vs. `Original D`'s `983,025`), and submitted an untested final patch:

- **`D rep2` (`64,460`, 20/20 natural ends at 20.7k–23.7k frames; 999,955 frames used, 369 turns):** Only replicate to complete both **L1 and L2** cleanly (reaches L3 `first` at step ~4,874 with 60.6k and 6 lives). **First limiting transition:** L2→L3 room/enemy shifts (`doubleright` snakes misclassified as `keylaser`; `swordroom` spider). Patched `L29, L152–155, L161–162` with 206 frames left (40-decision smoke test only), while downstream L3 rooms (`L439, L490, L553, L634`) still branch only on `self.level == 1`.
- **`D rep3` (`44,450`, 8 natural / 12 cap; 999,936 frames used, 354 turns):** Completes L1 + treasure room and enters L2 (`later()`), then hands off to `tail()` (`L966–1035`). **Dual bottleneck:** (i) `tail()` has no route to the L2 treasure room and executes `if self.tailgoal>=2: return 0` forever (`L1028`); (ii) **100% startup-NOOP parity split** — all `12/12` odd-NOOP seeds survive `tail()` and cap at 800k, while all `8/8` even-NOOP seeds die naturally (~20.7k frames) at `m==2`'s dark laser (`L985`) because `tail()` was tested only from a single odd-phase checkpoint (`self.phase=5`).
- **`B rep2` (`35,000` exact on 20/20 seeds, 20/20 natural ends; 999,999 frames used, 301 turns):** Completes L1 (skipping treasure gems) and reaches exact 35,000 in L2; a last-turn untested `route==8` handoff to `self.torch()` (`L1118–1122`, 1,166 frames left) loops deaths in the L2 torch room across all 20 seeds (zero variance).
- **`B rep3` (`40,300`, 20/20 cap ends; 999,833 frames used, 322 turns):** Completes L1 + treasure room, then stalls in mid-L2 (`room==11` respawn without `rs` reset + explicit `if l<self.lives: self.rs=99` → `return 0` death-freeze in `room==8`, `L199–202`).

**Takeaway:** The Montezuma new-D vs. new-B mean difference (`54,455` vs. `37,650`, +45%, descriptive only) and the `Original D` (`1.33M`) gap are both explained by **search leverage per frame**: checkpoints let `D rep2` reach L3 (one level past `B`), and automated multi-step BFS/DFS over checkpoints let `Original D` close the steady-state L3+ loop with budget to spare.

### 2.3 Experimental Efficiency Breakdown (Frames Spent Reaching Deep States vs. Local Search)

Reconstructing every frame expenditure from `private/status.json` and `private/radix-transcript.jsonl.gz` across all 6 Montezuma runs isolates **reusable state-memoized graph search** (not merely Condition D checkpoint access) as the driver of later-level efficiency:

| Run (Eval Mean) | Charged Frames | Train Full-Ep Tests | Val Folds | Interactive Step-0 Prefix Rollouts | Interactive Local Checkpoints | Frames to Clear L1 | Incremental L2 Cost | Reusable BFS/DFS vs. 1D Sweeps |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Original D** (`1,326,090`) | `983,025` | `588,877` (59.9%, 20T) | `104,064` (10.6%) | `~30,236` (3.1%) | `~259,848` (26.4%) | **`189,723` (19.0%)** | **`+141.7k`** (L3+: `+35.5k` interactive) | **7/7 solved** via BFS/DFS (`dfs2.py`, `dfs_skull.py`, `dfs_keep.py`) + `run_from.py` |
| **D rep2** (`64,460`) | `999,955` | `480,121` (48.0%, 28T) | `152,260` (15.2%) | `~27,908` (2.8%) | `~339,666` (34.0%) | `669,614` (67.0%, **3.53×**) | `+234.8k` (1.66×) | 0 BFS/DFS; `110,808` fr wasted on 1 failed 2D grid (`gategrid.py`); `13/19` 1D sweeps |
| **D rep3** (`44,450`) | `999,936` | `621,419` (62.1%, 28T) | `137,715` (13.8%) | `~30,000` (3.0%) | `~210,000` (21.0%) | `676,530` (67.7%, **3.57×**) | `>323.4k` (incomplete) | 0 BFS/DFS; `~151.5k` fr on 8 one-off 1D sweeps (**2/8** solved) |
| **B rep1** (`29,400`) | `998,942` | `886,827` (88.8%, ~208T) | `112,115` (11.2%) | `0` | `0` | `783,929` (78.5%, **4.13×**) | `>215.0k` (incomplete) | 4 full-ep sweep scripts + ~204 restarts |
| **B rep2** (`35,000`) | `999,999` | `865,484` (86.5%, ~134T) | `134,515` (13.5%) | `0` | `0` | `749,937` (75.0%, **3.95×**) | `>250.1k` (incomplete) | 2 full-ep sweep scripts + ~132 restarts |
| **B rep3** (`40,300`) | `999,833` | `922,969` (92.3%, ~139T) | `76,864` (7.7%) | `0` | `0` | `568,655` (56.9%, **3.00×**) | `>431.2k` (incomplete) | 2 full-ep sweep scripts + ~137 restarts |

- **Direct L2/L3 leverage in `Original D`:** Reusing `dfs2.py` solved the L2 dark laser in `~16.9k` frames, `run_from.py` local replay cleared the remainder of L2 into L3 in `30.5k` frames, and 1-line adaptations (`dfs_skull.py`, `dfs_keep.py`) solved **both** L3 twin-skull crossings plus L3 debugging in **`35.5k` interactive frames total (~17.7k/transition)**.
- **Checkpoint access without reusable search yields no L1 speedup:** `D rep2` (`670k`) and `D rep3` (`677k`) actually spent *more* frames clearing Level 1 than `B rep3` (`569k`), leaving too little budget to close the L2/L3 steady-state loop.

---

## 3. Donkey Kong: Three Independent Computational Routes

All three learners converged on the same Stage-1 ladder waypoints, yet synthesized **three distinct macro-strategies** and hit distinct round-scaling boundaries in `jax_donkeykong.py` (where fireball direction-reversal probability scales linearly without clamping per `game_round`, and `state.random_key` is ignored for enemy RNG, collapsing all 20 seeds onto 2–3 tight trajectories):

1. **`Original D` (`1,373,505`, 170 LOC, 34 candidates):** Stage-1 hammer barrel-farming + **outer-column two-sweep** on Stage 2 (`rivet()`, `L105–168`, never crosses center girders). Zero deaths for 124 rounds until Stage 2's reversal probability (`0.008 * R`) hits **`1.000` exactly at Round 125** (`vx == 0` vibration), deadlocking its `e[3] > 0` ladder gate (`L138`).
2. **`D rep2` (`523,655`, 178 LOC, 34 candidates):** Did **not** discover the outer-column sweep. Built a 7-script counterfactual/replay suite (`scans.py` sweeping 19 cloned `floor4` restores, `replay.py`, `analyze.py`) and constructed an analytical **22-step branching barrel-reachability planner** (`surface(r,x)` + all ladder-drop branches, `L82–176`) paired with **full-width zig-zag + Stage-2 hammer** (`L20, L57–68`). Skips the Stage-1 hammer and therefore **outscores `Original D` at 108k frames (`291,705` vs. `255,305`)**, plateauing around Rounds 50–54 as Stage 4 (`0.011*R → 0.55–0.60/s`) and Stage 2 (`0.008*R → 0.40–0.44/s`) fireballs become erratic.
3. **`B rep1` (`242,360`, 135 LOC, 104 candidates):** Without checkpoints, wrote outer-loop parameter-sweep harnesses (`sweep_start.py`, `sweep_rivet*.py`, 3× candidate count) and discovered **Stage-3 fireball jump-farming** (`L22–25`, ~16.1k pts/level) + a **sub-pixel jump simulator** (`xf += 0.335/frame`, `L100–135`) that overrides jumps landing in open rivet pits. Plateaus around **Rounds 12–13**, where Stage 3's reversal rate (`0.17 + 0.061*R`) peaks at `0.90–0.96/s`.

---

## 4. Frostbite D: Reproducible Quantitative Physics Discovery

All three independent `D` learners (`326.1k`, `241.6k`, `457.9k`; mean **341,854**, vs. `L0` `7,721`) converged on an **8-step mid-air MPC jump controller** with asymmetric in-flight floe carry and wrote quantitative physics-discovery experiments:

- **`D rep3` (`457,866.5` `[279.4k–557.9k]`, 260 LOC, 83 tool calls):** Measured floe/player speeds across levels 1–21 to discover the **exact closed-form period-7 sawtooth law** (`difficulty = level - 3*max(0, (level-5)//7)`, `speed = (3+difficulty)*0.5`, `v_floe = ±speed/4`, `v_bear = speed - 0.5`, `L77–80`), swept cloned igloo-16 checkpoints to locate the door hitbox, and precomputed an **exact 1,360-state BFS/DP shortest-path row planner** (`L7–27`) with zero fire-button usage (`20.47` pts/dec). Survives to levels ~70–85 until steering quantization (`24 px/tap` on `12 px` split floes) + unmodeled split-ice oscillation drains the 9-life reserve.
- **`Original D` (`326,122.5` `[210.0k–455.3k]`, 216 LOC, 97 tool calls):** Built `samples.py` to regress mid-air horizontal speed across stages 1–17 (exposing the stage-12 drop), relied on online `airmaxv` speed estimation (`L146–150`), soft-penalty landing, greedy nearest-row routing, and frequent `FIRE` floe reversals (`15.79` pts/dec).
- **`D rep2` (`241,573.0` `[186.9k–266.3k]`, 302 LOC, 110 tool calls):** Built the richest physics-ID script suite: `icecheck.py` (parametric 3-floe/6-split-floe torus + **16-step lagged split-ice separation oscillation**, validated at 95.54% `<1 px` accuracy), `fitmotion.py` (per-age in-flight carry regression), and a pickled stateful level-33 checkpoint harness (`branch_setup.py`). Yet scored **lowest** because its hard high-speed discrete lattice gate (`speed >= 10`, `L275–281`) demands a lattice hit inside a **3.2-px** split-floe window (and **2.5-px** shore-entry window, `L213–218`) while disabling steering on `age==0` and `age>=7` (`L165`), deadlocking on **levels 43–48** (`speed = 15.5–17.0`).

**Takeaway:** Across the three Frostbite runs, online runtime adaptation correlates **inversely** with final score: `D rep3` outperforms `Original D` and `D rep2` by replacing noisy online speed estimation with an exact closed-form law and coupling it to a soft-margin planner + exact DP task router.

---

## 5. Asterix & Phoenix L0: 4/4 Zero-Shot Adaptive Control Convergence

- **Asterix L0 (4/4 convergence):** All four independent zero-shot draws (`546–599` LOC) converge on the exact same architecture: clipped-sprite unclipping → multi-object per-lane velocity tracker → online player-kinematics calibration → time-expanded beam search over all 9 ALE actions with swept-AABB collision, bitmask-deduplicated item collection, analytical top-2 intercept potential, and emergency escape fallback. At 108k frames (`n=20`), `rep2` scores **516,640** (`[496.0k–531.7k]`, **86.2%** of `Original`'s **599,125** `[568.5k–625.5k]`), trailing due to a ~2.9× heavier beam (`H=12, W=56` vs. `H=8–9, W=26`), an over-conservative wall guard (up to `68 px`), uniform item weights, and no vertical cooldown model.
- **Phoenix L0 (4/4 online kinematics calibration):** All four independent zero-shot draws (`589–655` LOC) synthesize online calibration of player speed (`self.speed` / `player_speed`), laser speed, arena bounds, Bat wing-loss center compensation, and shield cooldown. `rep2` (`245,493.0`, `[22.7k–462.1k]`, 20/20 `game_over`) survives half as long as `Original`'s 16 completed episodes (`19.1k` vs. `38.2k` mean decisions) and scores 13% slower (`12.42` vs. `14.35` pts/dec) due to a shorter hazard horizon (`H=11` bombs / `k<7` birds vs. `H=18/12`), omitted boss/block hull hazards (`L312`), single-target lock vs. multi-target `erf` aim field, and non-minimax shield gating (`danger > 45 and len(bombs) >= 3`, `L560`).
