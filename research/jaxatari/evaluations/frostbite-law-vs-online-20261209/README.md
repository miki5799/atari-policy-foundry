# Frostbite 2×2 Causal Intervention: Discovered Analytical Law vs. Online Estimation

**Date:** 2026-12-09  
**Parent policy:** `apf6-frostbite-d-20261209-rep3-a01` (`private/frozen/policy.py`, `sha256[:12] = 3f02ad9f63dd`, 260 LOC, `gpt-6.1-sol xhigh`, `jaxtari-v1`).  
**Script & raw outputs:** [run_experiment.py](run_experiment.py), [RESULTS.json](RESULTS.json) (`cell_*.json`).  
**Protocol:** `N = 20` identical held-out seeds (`200007001–200007020`), `jaxtari-v1`, `action_repeat = 4`, `sticky = 0.0`, Atari `NOOP[0, 30]`, `108,000` native-frame cap (`27,000` decisions). One `Runtime` per subprocess. The replacement online estimator was specified from first principles before running any evaluation seed and never tuned on evaluation episodes.

---

## Experimental Question & Design

`Frostbite D rep3` (`3f02ad9f63dd`) autonomously discovered the exact period-7 sawtooth speed law of Frostbite (`L77–80`):

$$d(l) = l - 3\max\!\left(0,\left\lfloor\frac{l-5}{7}\right\rfloor\right), \qquad v_{\text{player}}(l) = \frac{3 + d(l)}{2}, \qquad v_{\text{floe}}(r, l) = \pm \frac{v_{\text{player}}(l)}{4}$$

and used `L80` to overwrite its own earlier 8-step online floe-velocity estimator (`L66–76`). Holding the entire downstream controller fixed (1,360-state BFS/DP row router, `drift()`, `target()`, `reflect()`, jump steering), we compare two speed-prediction modules in a 2×2 factorial design:

- **Analytical (`3f02ad9f63dd`, unmodified):** Uses the discovered closed-form law (`L77–80`).
- **Online (`35ad7fe5b6c6`):** Replaces `L77–80` with `rep3`'s own 8-step sliding-window floe-velocity estimator (`L66–76`, widened match window `<12` px) plus an 8-sample median mid-air player-steering speed estimator (resetting sample buffers on level increment).
- **Environments (official `jaxtari-v1`, zero simulator edits):**
  - **Original (`mods=[]`):** Standard Frostbite dynamics (`v_floe = ±v_player/4`).
  - **Changed speed dynamics (`mods=["static_misaligned_ice"]`):** Official JAXtari `_StaticIceMod + _MisalignedIceMod`, setting floe velocity to `0.0` while preserving player air-speed scaling.

---

## Results (`N = 20` Paired Seeds)

| Policy Module | Environment | Return (`mean ± SD`) | Median `[min, max]` | Max Level | Jump Landing Rate | Floe Vel MAE (px/dec) | Player Speed MAE (px/dec) |
|---|---|---:|---|---:|---:|---:|---:|
| **Analytical Law** (`3f02ad9f63dd`) | **Original** | **392,031.5 ± 121,840.9** | `377,095` `[203.8k, 545.1k]` | `67.2` | `67.15%` | `0.8758` | **`0.0045`** |
| **Online Estimator** (`35ad7fe5b6c6`) | **Original** | **392,382.0 ± 97,230.3** | `410,190` `[208.6k, 508.9k]` | `67.2` | `66.95%` | `0.8786` | `0.9856` |
| **Analytical Law** (`3f02ad9f63dd`) | **`static_misaligned_ice`** | **228,603.5 ± 28,494.5** | `240,070` `[149.9k, 245.3k]` | `41.8` | `50.68%` | **`2.4281`** | **`0.0045`** |
| **Online Estimator** (`35ad7fe5b6c6`) | **`static_misaligned_ice`** | **397,163.5 ± 126,856.8** | `440,000` `[204.1k, 537.4k]` | **`68.9`** | **`70.10%`** | **`0.2751`** | `0.4518` |

### Paired Contrasts (Exact/Monte-Carlo Two-Sided Sign-Flip Permutation, 100k draws)

| Contrast | Mean Δ (`± SD`) | Seed Wins | Two-Sided $p$ |
|---|---:|---|---:|
| `Online − Analytical` (**Original**) | **`+350.5`** (`± 163,551`) | `11/20` Online, `9/20` Analytical | `0.9923` |
| `Online − Analytical` (**`static_misaligned_ice`**) | **`+168,560.0`** (`± 129,235`, **+73.7%**) | **`16/20` Online**, `4/20` Analytical | **`0.00011`** |
| **2×2 DiD** `(Online − Analytical)_mod − (Online − Analytical)_orig` | **`+168,209.5`** (`± 214,307`) | **`17/20 > 0`** | **`0.00261`** |

---

## Scientific Interpretation

1. **Zero nominal performance penalty for online estimation inside a closed-loop replanner:** On original Frostbite, the analytical law achieves **219× lower player-speed prediction error** (`0.0045` vs. `0.9856 px/dec`), yet both controllers achieve statistically indistinguishable return (`392.0k` vs. `392.4k`, `p = 0.992`), identical max level (`67.2`), and virtually identical landing success (`67.15%` vs. `66.95%`). Because `D rep3` replans `tx` mid-air on every step of the 8-step jump with a soft landing margin, small transient estimation lag at level transitions is absorbed without degrading competence.
2. **Sharp brittleness of compiled analytical knowledge under dynamics shift:** Under `static_misaligned_ice` (`v_floe = 0`), the analytical law continues predicting `±v_player/4` (`floe_mae` jumps `0.88 → 2.43 px/dec`), cutting jump landing success by **−16.5 pp** (`67.2% → 50.7%`), truncating progression by **−25.4 levels** (`67.2 → 41.8`), and collapsing return by **−41.7%** (`392.0k → 228.6k`).
3. **Full adaptation under shift:** On the exact same modified environment and frozen downstream planner, the untuned observation-based estimator cuts floe velocity MAE **8.8×** (`2.428 → 0.275 px/dec`), lifts landing success **+19.4 pp** (`50.7% → 70.1%`), adds **+27.1 levels** (`41.8 → 68.9`), and preserves full **397.2k** competence (**`DiD = +168,209.5`**, `17/20 > 0`, **`p = 0.00261`**).

**Takeaway on explicit knowledge vs. adaptive estimation:** Together with `Phoenix L0 × fast_player` (`p = 0.00034`) and `Enduro B × snow` (`17/20` backfire), this establishes a clear principle: when a closed-loop planner already absorbs small estimation noise, retaining a simple observation-based estimator pays negligible cost in-distribution while providing dramatic robustness (`+73.7%`, `p = 0.00011`) when an acquired analytical law breaks under dynamics shift.
