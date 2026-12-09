# Asterix L0 Causal Calibration Ablation

**Date:** 2026-12-09  
**Parent policy:** `apf6-asterix-l0-20261205-a01` (`private/frozen/policy.py`, `sha256[:12] = e79b7c6909a8`, 550 LOC, `gpt-6.1-sol xhigh`, `jaxtari-v1`, 0 learning frames).  
**Script & raw outputs:** [run_experiment.py](run_experiment.py), [RESULTS.json](RESULTS.json) (`cell_*.json`).  
**Protocol:** `N = 20` identical held-out seeds (`200008001–200008020`), `jaxtari-v1`, `action_repeat = 4`, `sticky = 0.0`, Atari `NOOP[0, 30]`, `108,000` native-frame cap (`27,000` decisions). One `Runtime` per subprocess.

---

## Experimental Question & Variants

All 4 independent zero-shot `Asterix L0` policies synthesize online player-kinematics and object-velocity calibration (`x_speed`, `vertical_mode`, `v_period`, per-object EMA velocity, and `lane_velocity`). To test whether online calibration causally drives zero-shot competence — rather than merely appearing consistently in the code — we ablate the two calibration subsystems of `e79b7c6909a8` while preserving the entire 9-action swept-AABB beam planner (`H=8–9, W=26`) and top-2 intercept potential identically:

1. **`original` (`e79b7c6909a8`):** Full online calibration (learns `x_speed: 4.0 → 8.0`, `vertical_mode: 0 → 1` discrete lanes, `obj_speed: 4.0 → 8.0`).
2. **`no_player_calib` (`567468dcfc10`):** `_learn_motion` disabled (frozen at initial priors `x_speed=4.0, diagonal_speed=4.0, y_speed=8.0, vertical_mode=0, v_period=1`).
3. **`no_object_vel_calib` (`aa4c519ff8d9`):** `_track` velocity learning disabled (frozen at `speed=4.0`, no EMA / `lane_velocity` updates; keeps track matching and direction).
4. **`no_calib` (`b6567ab66f50`):** Both `_learn_motion` and `_track` velocity learning disabled (pure uncalibrated beam planner around initial priors `x=4, y=8, obj=4`).

---

## Results (`N = 20` Paired Seeds, 108k-Frame Cap)

| Variant (`sha256[:12]`) | 108k Return (`mean ± SD`) | Median `[min, max]` | Retention vs. Orig | Paired Δ (`± SD`) | Orig Wins | $p$ (2-sided) | Cap | Deaths | Obj Vel MAE |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **`original`** (`e79b7c6909a8`) | **599,550.0 ± 16,029.5** | `601,500` `[572.0k, 634.5k]` | 100.0% | — | — | — | `20/20` | `1.15` | `0.0009` |
| **`no_player_calib`** (`567468dcfc10`) | **574,900.0 ± 13,775.1** | `571,500` `[556.0k, 598.5k]` | **95.9%** | `−24,650.0 ± 17,952` | `19/20` | **`1e-5`** | `20/20` | `1.00` | `0.0004` |
| **`no_object_vel_calib`** (`aa4c519ff8d9`) | **562,875.0 ± 12,736.1** | `562,750` `[536.0k, 581.5k]` | **93.9%** | `−36,675.0 ± 22,264` | `19/20` | **`1e-5`** | `20/20` | `1.15` | `3.3710` |
| **`no_calib`** (`b6567ab66f50`) | **567,425.0 ± 16,214.3** | `566,500` `[544.0k, 597.5k]` | **94.6%** | `−32,125.0 ± 21,535` | `19/20` (0 loss, 1 tie) | **`1e-5`** | `20/20` | `1.05` | `3.3636` |

---

## Scientific Interpretation

1. **Online calibration is causally active and statistically sharp, NOT dead code:** Disabling player kinematics calibration, object velocity calibration, or both reduces 108k return on **19/20 paired seeds** (`p = 1e-5` in all three ablations), by **−24.7k (−4.1%)**, **−36.7k (−6.1%)**, and **−32.1k (−5.4%)** respectively, while object-velocity prediction MAE jumps **3,700×** (`0.0009 → 3.37 px/dec`).
2. **Yet closed-loop beam replanning — not online calibration — carries ~95% of nominal zero-shot competence:** Even with **all** online calibration removed (`no_calib`, frozen at `x=4, y=8, obj=4` despite true speed reaching `8.0 px/dec`), the policy still survives `20/20` episodes to the 108k-frame cap (`1.05` vs. `1.15` deaths) and retains **94.6%** of return (`567.4k`).
3. **Unifying link to Frostbite 2×2 and Phoenix L0 × `fast_player`:** Across all three games, a **closed-loop forward-model replanner** absorbs moderate dynamics mismatch on nominal environments (yielding `0%` gap in nominal Frostbite, `0%` in nominal Phoenix, and only `−5.4%` in nominal Asterix). Online calibration delivers modest in-distribution refinement (`+5.4%` in Asterix) and becomes decisively load-bearing when dynamics shift outside the initial prior (`+73.7%` in Frostbite `static_misaligned_ice`; `+36.5%` in Phoenix `fast_player`).
