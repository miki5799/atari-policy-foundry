# Matched-Protocol Competitive Baseline Analysis (8 December 2026)

**Scope:** Protocol-aligned evaluation of frozen APF policies (`apf6-*`, `apf-ab-*`, `apf6t-*`, excluding Asteroids) against the closest published object-centric neurosymbolic / programmatic-policy baselines (`NUDGE`, `SCoBots`, `BlendRL`, `GRAIL`, `ESBM`, `Code to Control`) and pixel Deep RL context (`Atari100K`, `Beyond the Rainbow`, `MEME`, `Muesli`, `Agent57`, `MuZero`, `Go-Explore`, `DQN-Zoo` Human/Random references).

All newly executed matched-protocol evaluations (12 twenty-seed cells on `jaxtari-v1`, `action_repeat=4`, `noops ∈ [0, 30]`, disjoint diagnostic seeds `200005001–200005020`) and exact policy provenance (`run_id`, `sha256[:12]`, `charged_native_frames`) are recorded in [RESULTS.json](RESULTS.json). Donkey Kong D and Montezuma's Revenge D sticky-action cells (`seeds 200003001–200003020`) are referenced without duplication from [p1-mechanism-interventions-20261208](../../evaluations/p1-mechanism-interventions-20261208/README.md). Published reference scores come from [atari-paper-scores-20260928](../../../reference-scores/atari-paper-scores-20260928/README.md), [ale-high-score-map-20261026](../../../reference-scores/ale-high-score-map-20261026/README.md), and `Code to Control` (`arXiv:2609.38733`).

---

## Protocol Boundary Conditions

Scores from different simulators, observation spaces, training budgets, and evaluation contracts are **not pooled into a single ranking**. This analysis aligns three specific evaluation axes while keeping resource and simulator differences explicit:

1. **Horizon alignment:** Standard Atari `108,000` native frames (30 simulated minutes — extracted from existing `checkpoint_returns["108000"]` across all evaluated APF runs), plus newly run **`20,000` native frames** matching `ESBM`'s JAXAtari evaluation cap.
2. **Stochasticity alignment:** Newly run **`sticky = 0.25`** (`N = 20` held-out seeds, `108k` cap) across 6 additional flagship games (`Frostbite`, `Seaquest`, `Kangaroo`, `Breakout`, `Ms. Pac-Man`, `Asterix`), joined with `Donkey Kong` and `Montezuma's Revenge` (`p1-mechanism-interventions-20261208`) for an 8-game `sticky = 0.25` matched suite.
3. **Modality & budget separation:** APF learners use **object-centric observations (`jaxtari-v1`)** and **pretrained LLM priors** within a **`≤ 1,000,000` native learning-frame budget** (`0` frames for `L0`, `12–73 min` wall clock). Published methods are separated into:
   - **Group A (Closest Object-Centric NSRL & Programmatic Baselines):** `NUDGE`, `SCoBots`, `BlendRL` (15k–25k episodes on OCAtari/HackAtari), `GRAIL` (10M–60M steps), `ESBM` (JAXAtari, 20k-frame cap), `Code to Control` (`arXiv:2609.38733`).
   - **Group B (Pixel Deep RL Context — different simulator & modality):** `Atari100K` (`400k` native frames), `200M–20B`-frame pixel RL (`Beyond the Rainbow`, `MEME`, `Muesli`, `Agent57`, `MuZero`, `Go-Explore` robustified), and `DQN-Zoo` Human/Random HNS references.

---

## 1. Primary 8-Game Matched-Protocol Comparison (`108,000` Native Frames, `sticky = 0.0` & `sticky = 0.25`)

All APF cells report `mean ± SD` over `N = 20` held-out episodes on `jaxtari-v1`.

| Game | APF Policy (`run_id`, `sha256[:12]`, learn frames) | APF `108k` (`sticky=0.0`) | **APF `108k` (`sticky=0.25`)** | Sticky Retention | Group A: Object-Centric NSRL / Programmatic Baselines | Group B: Pixel Deep RL Context (`108k` ALE unless noted) & Human Ref |
|---|---|---:|---:|---:|---|---|
| **Seaquest** | `apf-ab-seaquest-a-20261127-a01` (`e46c3c9b1e31`, `999k`, sol A) | `197,226 ± 43,258` *(jaxatari: `187,946`)* | **`153,931 ± 41,886`** | **78.0%** | **BlendRL**: `4,204 ± 10` (OCAtari, 25k eps) · **SCoBots-v5**: `2,411 ± 377` · **NUDGE**: `64` · **ESBM** (20k JAXAtari): `11,716 ± 3,715` *(APF 20k: `45,728`)* | **Human**: `42,055` · **EZ-V2** (400k): `1,974` · **BTR** (200M): `428,263` · **MEME** (200M): `474,165` · **Muesli** (200M, s0.25): `815,970` · **Agent57**: `999,998` |
| **Frostbite** | `apf6-frostbite-d-20261207-a01` (`35783d46e27a`, `996k`, sol D) | `324,509 ± 67,914` *(800k: `326,123`)* | **`263,733 ± 81,331`** | **81.3%** | **ESBM** (20k JAXAtari): `3,426 ± 972` *(APF 20k: `75,779`)* | **Human**: `4,335` · **PaMoRL** (400k): `3,711` · **MEME** (200M): `137,638` · **Muesli** (200M, s0.25): `301,694` · **Agent57**: `541,281` · **MuZero** (20B): `631,379` |
| **Donkey Kong** | `apf6-donkeykong-d-20261207-a01` (`294dc54ecf56`, `998k`, sol D) | `255,305 ± 250` *(800k: `1.37M`)* | **`72,950 ± 36,882`** *(s0.05: `246,550`)* | **28.6%** *(96.6% at s0.05)* | **BlendRL**: `3,541 ± 43` (HackAtari 1st stage, 15k eps) · **INTERPRETER**: `1,838` · **SCoBots**: `427` · **NUDGE**: `122` · **PPO**: `2,080` | **Human** (BlendRL ref): `7,320` · Community 2600 record: `302,500` *(JAXtari Round-125 singularity caps 800k at `1.37M`)* |
| **Kangaroo** | `apf6-kangaroo-d-20261207-a01` (`bdd973ab2cba`, `909k`, sol D) | `123,900 ± 0` *(800k: `916,700`)* | **`21,590 ± 17,823`** | **17.4%** | **BlendRL**: `12,619 ± 132` (HackAtari 1st stage/no-fall-coconut) · **SCoBots-v5**: `4,050 ± 218` · **NUDGE**: `3,058` · **ESBM** (20k, 1st-lvl/no-fall-coco): `104,010` *(APF 20k full 3-lvl: `21,880`)* | **Human**: `3,035` · **BBF** (400k): `6,615` · **Muesli** (200M, s0.25): `14,096` · **BTR** (200M): `14,300` · **MEME** (200M): `15,559` · **Agent57**: `24,034` |
| **Asterix** | `apf6t-asterix-d-20261203-a01` (`3ecacda1950b`, `1.0M`, DS D) *(sol L0 `e79b7c6909a8`, 0 fr: `599,125`)* | `549,870 ± 12,924` *(800k: `4.45M`)* | **`245,240 ± 182,168`** | **44.6%** | **NUDGE**: `6,259 ± 1,150` · **SCoBots-v5**: `5,080 ± 615` · **ESBM** (20k JAXAtari): **`96,600 ± 11,036`** *(APF 20k: `49,980` — ESBM higher at 20k)* | **Human**: `8,503` · **EZ-V2** (400k): `61,810` · **Muesli** (200M, s0.25): `316,210` · **BTR** (200M): `608,829` · **Agent57**: `991,384` |
| **Breakout** | `apf6t-breakout-b-20261204-a01` (`5eda9a4729cb`, `994k`, DS B) *(sol L0 `40f1b99d795f`, 0 fr: `179.6`)* | `767.1 ± 174.7` | **`383.4 ± 154.9`** | **50.0%** | **Code to Control**: `55.9 ± 42.5` · **Kuang et al.**: `46.4 ± 9.5` · **ESBM** (20k JAXAtari): `206.0` *(APF 20k: `621.6`)* | **Human**: `30.5` · **EZ** (400k): `414.1` · **LBC-BM** (1B) / HWR: `864` |
| **Ms. Pac-Man** | `apf6-mspacman-d-20261207-a01` (`479514ec27d5`, `996k`, sol D) | `18,327 ± 7,164` | **`16,772 ± 6,061`** | **91.5%** | — | **Human**: `6,952` · **STORM** (400k): `2,673` · **BTR** (200M): `13,200` · **MEME** (200M): `25,159` · **Muesli** (200M, s0.25): `65,278` · **MuZero** (20B): `243,401` |
| **Montezuma's Revenge** | `apf6-montezumarevenge-d-20261207-a01` (`83469650ffdc`, `983k`, sol D) | `188,700 ± 6,099` *(800k: `1.33M`)* | **`3,635 ± 1,827`** *(s0.05: `11,255`)* | **1.9%** *(6.0% at s0.05)* | — | **Human**: `4,753` · **Go-Explore robustified** (400k cap, s0.25, domain knowledge): `1,731,645` |

---

## 2. Matched `20,000`-Frame Horizon Comparison Against ESBM (JAXAtari Family, `sticky = 0.0`)

| Game | APF Policy (`sha256[:12]`, learn frames) | APF `20k` (`sticky=0.0`, N=20) | APF `20k` (`sticky=0.25`, N=20) | ESBM `20k` (JAXAtari, N=5) | Ratio (`sticky=0.0`) & Protocol Notes |
|---|---|---:|---:|---:|---|
| **Frostbite** | `apf6-frostbite-d-20261207-a01` (`35783d46e27a`, `996k`) | **`75,778.5 ± 4,262`** | `70,956.5 ± 14,515` | `3,426 ± 972` | **22.1×** (full game) |
| **Seaquest** | `apf-ab-seaquest-a-20261127-a01` (`e46c3c9b1e31`, `999k`) | **`45,728.0 ± 14,633`** | `52,577.5 ± 17,602` | `11,716 ± 3,715` *(EvoSymbol: `8,442`)* | **3.9×** (full game) |
| **Breakout** | `apf6t-breakout-b-20261204-a01` (`5eda9a4729cb`, `994k`) | **`621.6 ± 211.0`** | `383.4 ± 154.9` | `206.0` | **3.0×** |
| **King Kong** | `apf6-kingkong-d-20261207-a01` (`eb292dcaed49`, `993k`) | **`2,699.5 ± 1,220`** *(full ep: `4,810`)* | — | `2,726 ± 977` *(EvoSymbol: `1,426`; BlendRL: `858`)* | **~1.0× tie at 20k** (ESBM is first-level-only; APF plays full multi-level) |
| **Asterix** | `apf6t-asterix-d-20261203-a01` (`3ecacda1950b`, `1.0M`) | `49,980.0 ± 2,904` *(108k: `549,870`)* | `42,600.0 ± 14,485` | **`96,600 ± 11,036`** | **0.52× — ESBM higher at 20k** (APF surpasses at 108k; check wave pacing / simulator revision) |
| **Kangaroo** | `apf6-kangaroo-d-20261207-a01` (`bdd973ab2cba`, `909k`) | `21,880.0 ± 41` *(full 3-level game)* | `14,620.0 ± 7,435` | `104,010 ± 32` *(1st-level / no-falling-coconut)* | **Not same task** (ESBM disables falling coconuts and repeats stage 1) |

---

## 3. Remaining 7 Active Games (`108,000`-Frame Checkpoints, `sticky = 0.0`)

| Game | Best Evaluated APF Policy (`run_id`, `sha256[:12]`, learn frames) | APF `108k` (`sticky=0.0`) | Published Context (`108k` / ESBM / Human Ref) |
|---|---|---:|---|
| **Phoenix** | `apf6-phoenix-l0-20261207-a01` (`502572c63651`, `0` fr, sol L0) / `apf6t-phoenix-d-20261204-a01` (`b7a3962e193d`, `990k`, DS D) | **`368,879 ± 38,591`** (`n=18`) / `105,477 ± 41,174` | Human: `7,243` · ESBM (20k): `3,080` *(sol L0 24k: `66,333`)* · LBC-BM (1B): `999,999` |
| **Venture** | `apf6-venture-d-20261207-a01` (`40a8979abe4a`, `986k`, sol D) | **`8,956 ± 2,418`** (`n=16`, 4 timeout) | Human: `1,188` · MEME (1B): `2,860` · HWR: `38,900` |
| **Gravitar** | `apf6t-gravitar-a-s2-20261206-a01` (`f2c3e5cdf765`, `995k`, DS A) | **`6,780 ± 4,205`** | Human: `3,351` · MEME (1B): `20,875` |
| **King Kong** | `apf6-kingkong-d-20261207-a01` (`eb292dcaed49`, `993k`, sol D) | **`4,810 ± 2,830`** | BlendRL: `858 ± 379` · NUDGE: `866 ± 56` · ESBM (20k 1st-lvl): `2,726 ± 977` |
| **Skiing** | `apf6t-skiing-a-20261204-a01` (`d4b67f5d3de7`, `740k`, DS A) | **`−3,523.3 ± 16.1`** | Human: `−4,337` · SCoBots-v5: `−6,530 ± 3,326` · MEME (1B): `−3,273` *(ESBM `+20` uses non-ALE scale)* |
| **Bank Heist** | `apf6t-bankheist-c-20261205-a01` (`940bf4725cfe`, `990k`, DS C) | **`1,067 ± 393`** | Human: `753` · EZ-V2 (400k): `1,317` · MEME (1B): `87,793` *(ESBM `4.19M` uses modified scale)* |
| **Enduro** | `apf6t-enduro-b-20261204-a01` (`0d3d6cea18f2`, `996k`, DS B) | **`1,000 ± 340`** *(20-seed panel: `1,096`)* | Human: `861` · ESBM (20k): `105` *(APF 24k: `~440`)* · LBC-BM (1B): `14,333` |

---

## Key Conclusions & Honest Qualifications

1. **Competitive baseline holds under matched horizons and sticky actions — for closed-loop controllers.** Under standard `sticky = 0.25` at `108k` frames with `≤ 1M` native learning frames, closed-loop APF policies retain **78–92%** of base performance on `Ms. Pac-Man D` (`16,772`), `Frostbite D` (`263,733`), and `Seaquest A` (`153,931`), and **17–50%** on `Breakout B` (`383.4`), `Asterix D` (`245,240`), `Donkey Kong D` (`72,950`), and `Kangaroo D` (`21,590`) — still substantially exceeding published object-centric NSRL (`BlendRL`, `SCoBots`, `NUDGE`) and `Code to Control` baselines and approaching or surpassing 200M-frame pixel RL (`MEME`, `Beyond the Rainbow`, `Muesli`) on `Frostbite`, `Ms. Pac-Man`, and `Kangaroo`.
2. **Open-loop macro policies remain fragile to stochastic action repeats.** `Montezuma's Revenge D` drops from `188,700` to `11,255` (`p=0.05`, 6.0%) and `3,635` (`p=0.25`, 1.9%), cleanly illustrating the structural gap between closed-loop reactive control and multi-step open-loop room macros (`self.seq`).
3. **Honest negative/non-matched cases:** At `20k` frames, `ESBM` outperforms `apf6t-asterix-d` (`96,600` vs. `49,980`), and `King Kong D` ties `ESBM` (`2,700` vs. `2,726`). Table 1 reports single-learner top policies (`n = 1` learner per `gpt-6.1-sol` cell), not population means across independent learner seeds; subsequent independent replications ([independent-discovery-replications-20261209](../independent-discovery-replications-20261209/README.md)) further raised `108k` (`sticky=0.0`) ceilings on **Frostbite D rep3** (`455,214`) and **Donkey Kong D rep2** (`291,705`, outscoring Original D's `255,305` at `108k`), while confirming multi-replicate competence on **Asterix L0 rep2** (`516,640` at `108k`). Exact per-game protocol verification from the original PDFs of `Code to Control` (`arXiv:2609.38733`) and `Nie et al.` (`arXiv:2603.23994`) remains a pre-submission citation check (web metadata alone does not expose their full per-game evaluation tables).
