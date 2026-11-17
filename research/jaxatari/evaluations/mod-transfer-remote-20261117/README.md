# Frozen-policy mod transfer: remote completion on GitHub Actions (17 November 2026)

This record documents the completion of the outstanding Frostbite and Ms. Pac-Man
frozen-policy mod-transfer evaluations through the redesigned APF evaluation
framework (`tools/evaluate.py --remote ubuntu-24.04`), addressing issues
[#11](https://github.com/miki5799/atari-policy-foundry/issues/11),
[#12](https://github.com/miki5799/atari-policy-foundry/issues/12),
[#21](https://github.com/miki5799/atari-policy-foundry/issues/21) and
[#22](https://github.com/miki5799/atari-policy-foundry/issues/22).

## 1. Inventory of existing evidence and remaining cells

### Retained complete evidence (not recomputed)

- **Kangaroo mod transfer** ([`kangaroo-mod-transfer-20261027`](../kangaroo-mod-transfer-20261027/README.md)):
  All 28 cells (four frozen policies `free`, `rollout`, `a32`, `v412` across seven
  conditions `base`, `center_ladders`, `invert_ladders`, `four_ladders`,
  `spawn_on_second_floor`, `high_thrown_coconuts`, `no_thrown_coconut`) completed on
  27 October 2026 and are retained without recomputation.
- **27 October Frostbite / Ms. Pac-Man campaign**
  ([`frostbite-mspacman-mod-transfer-20261027`](../frostbite-mspacman-mod-transfer-20261027/RESULT.md),
  `.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01/`):
  54 policy × condition groups (six policies per game across three Frostbite
  conditions on paired seeds `100002488..100002507` and six Ms. Pac-Man conditions on
  paired seeds `100002510..100002529`). **42 of 54 groups** completed all 20 episodes
  and are retained as-is:
  - Frostbite `left_igloo`: all 6/6 policies complete.
  - Frostbite `base`: 4/6 complete (`fixed0_free`, `fixed0_rollout`, `v412`, `a32`).
  - Frostbite `early_bear`: 4/6 complete (`fixed0_free`, `fixed0_rollout`, `broad8_free`, `a32`).
  - Ms. Pac-Man `set_maze_1`, `set_maze_2`, `set_maze_3`, `set_maze_4`: all 24/24 groups complete.
  - Ms. Pac-Man `base`: 4/6 complete (`fixed0_free`, `broad8_free`, `broad8_rollout`, `v412`).
- **16 November local follow-up** (`.runs/_diagnostics/mod-transfer-followup-20261116/`):
  Ran 18 groups overnight on two newly allocated 20-seed panels (`100002544..100002563`
  for Ms. Pac-Man `base` + `random_ghost_navigation`, and `100002726..100002745` for
  Frostbite `base` + `early_bear` on `broad8_free`, `broad8_rollout`, `v412`).
  **15 of 18 groups** completed all 20 episodes; 3 groups lost 1 episode each to
  `PolicyError: Policy response timeout` (including one during a 690 s laptop sleep).

### Why historical episodes timed out

All five affected frozen policies (`broad8_free`, `broad8_rollout`, `v412` on
Frostbite; `fixed0_rollout`, `a3` on Ms. Pac-Man) are bounded $O(1)$ per step:
replaying the recorded public-input traces shows maximum single-step latencies of
1.7 ms to 83.2 ms, well below the 2.0 s `PolicyProcess` pipe deadline. On the local
macOS laptop, memory compression/swap pressure (~1.6 GiB free RAM) and sleep/wake
transitions caused occasional >2.0 s IPC stalls over 50,000–200,000 decisions.

### Outstanding incomplete groups (15 total: 12 on 27 Oct panels + 3 on 16 Nov panels)

| # | Evaluation ID | Game | Condition | Policy (`run_id`) | Panel seeds | Historical failure |
|---:|---|---|---|---|---|---|
| 1 | `mod-transfer-oct27-mspacman-base-fixed0-rollout` | `mspacman` | `base` | `seedaccess-mspacman-fixed0-rollout-20261021-01` | `100002510..100002529` | 1 timeout (`100002513`) |
| 2 | `mod-transfer-oct27-mspacman-rgn-fixed0-rollout` | `mspacman` | `random_ghost_navigation` | `seedaccess-mspacman-fixed0-rollout-20261021-01` | `100002510..100002529` | stopped at 5/20 seeds |
| 3 | `mod-transfer-oct27-mspacman-base-a3` | `mspacman` | `base` | `jaxatari-mspacman-a3-sol61-xhigh-20261002-01` | `100002510..100002529` | 1 timeout (`100002516`) |
| 4 | `mod-transfer-oct27-mspacman-rgn-broad8-rollout` | `mspacman` | `random_ghost_navigation` | `seedaccess-mspacman-broad8-rollout-20261021-01` | `100002510..100002529` | stopped at 5/20 seeds |
| 5 | `mod-transfer-oct27-mspacman-rgn-v412` | `mspacman` | `random_ghost_navigation` | `jaxatari-mspacman-v412-gpt61-sol-xhigh-20260930-02` | `100002510..100002529` | stopped at 5/20 seeds |
| 6 | `mod-transfer-oct27-mspacman-rgn-broad8-free` | `mspacman` | `random_ghost_navigation` | `seedaccess-mspacman-broad8-free-20261021-01` | `100002510..100002529` | stopped at 5/20 seeds |
| 7 | `mod-transfer-oct27-mspacman-rgn-a3` | `mspacman` | `random_ghost_navigation` | `jaxatari-mspacman-a3-sol61-xhigh-20261002-01` | `100002510..100002529` | stopped at 5/20 seeds |
| 8 | `mod-transfer-oct27-mspacman-rgn-fixed0-free` | `mspacman` | `random_ghost_navigation` | `seedaccess-mspacman-fixed0-free-20261021-01` | `100002510..100002529` | stopped at 5/20 seeds |
| 9 | `mod-transfer-oct27-frostbite-base-broad8-free` | `frostbite` | `base` | `seedaccess-frostbite-broad8-free-20261021-01` | `100002488..100002507` | 1 timeout (`100002504`) |
| 10 | `mod-transfer-oct27-frostbite-base-broad8-rollout` | `frostbite` | `base` | `seedaccess-frostbite-broad8-rollout-20261021-01` | `100002488..100002507` | 2 timeouts (`100002500, 100002504`) |
| 11 | `mod-transfer-oct27-frostbite-early-bear-broad8-rollout` | `frostbite` | `early_bear` | `seedaccess-frostbite-broad8-rollout-20261021-01` | `100002488..100002507` | 2 timeouts (`100002490, 100002502`) |
| 12 | `mod-transfer-oct27-frostbite-early-bear-v412` | `frostbite` | `early_bear` | `jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-02` | `100002488..100002507` | 1 timeout (`100002504`) |
| 13 | `mod-transfer-nov16-mspacman-rgn-a3` | `mspacman` | `random_ghost_navigation` | `jaxatari-mspacman-a3-sol61-xhigh-20261002-01` | `100002544..100002563` | 1 timeout (`100002558`) |
| 14 | `mod-transfer-nov16-frostbite-early-bear-broad8-rollout` | `frostbite` | `early_bear` | `seedaccess-frostbite-broad8-rollout-20261021-01` | `100002726..100002745` | 1 timeout (`100002744`) |
| 15 | `mod-transfer-nov16-frostbite-early-bear-v412` | `frostbite` | `early_bear` | `jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-02` | `100002726..100002745` | 1 timeout (`100002740`) |

## 2. Porting and Parity Verification

All 12 candidate parent runs were migrated to `schema_version: 3` (`python-bundle`,
`upstream_commit: c805a3db961c9d1a503af5791b320965d337b02c`, `sticky_probability: 0.0`,
`startup: {'activation': None, 'noop_native_frames': None, 'seed_protocol': 'split-native-sticky-separate-noops-v1'}`).

Minimal framework extensions on `main` (runtime package `mod-transfer-remote-20261117`,
commit `adb85e78d015ecd86ecca6f906cae5f987df529f`):

1. **Evaluation-only game modifications (`"mods": [...]`)**: `Runtime` constructs
   `jaxatari.core.make(game, mods=list(mods), allow_conflicts=False)` when `mods` is
   specified and `training=False`, verifies the upstream action set, attaches the
   unchanged `Projector(game, self._env)` and compiles the same `make_advance` step
   kernel.
2. **Predeclared shared panels and repeatable attempts ([#21](https://github.com/miki5799/atari-policy-foundry/issues/21))**:
   `starts: {"panel": [...]}` reuses already-allocated held-out seeds in
   `run-registry.json` without advancing `next_seed`. Execution attempts are tracked
   in `private/attempts.json` and `attempts/attempt-XX/`; technical failures or
   incomplete panels can be retried on the same panel without consuming new seeds,
   and `--rerun` executes a reproducibility attempt without overwriting a completed
   primary result.
3. **Detached remote dispatch and unattended queue ([#12](https://github.com/miki5799/atari-policy-foundry/issues/12), [#22](https://github.com/miki5799/atari-policy-foundry/issues/22))**:
   `tools/evaluate.py execute DIR --remote RUNNER --detach` dispatches the workflow
   and records `database_id` and `run_url` in `private/remote.json`; a subsequent
   `execute` reattaches and imports the finished artifact. `tools/evaluate.py queue`
   advances through reserved evaluation directories with bounded concurrency
   (`--max-parallel 5`) and writes live progress to
   `.runs/_diagnostics/mod-transfer-remote-20261117-queue.json`.

### Qualification and parity evidence

- **18/18 qualification prefix parity**: all 18 64-decision qualification checks of
  `frostbite-mspacman-mod-transfer-20261027` (`base`, `left_igloo`, `early_bear`,
  `set_maze_1`..`4`, `random_ghost_navigation`) matched the historical `public_hashes`
  100% bit-for-bit.
- **4/4 local full-episode modded parity**: replaying completed historical modded
  episodes through `final_episode` matched exact decision counts and returns
  (`frostbite/left_igloo/v412` seed `100002488`: 746 decisions, return `160.0`;
  `frostbite/early_bear/fixed0_free` seed `100002489`: 739 decisions, return `160.0`;
  `mspacman/set_maze_2/v412` seed `100002525`: 330 decisions, return `620.0`;
  `mspacman/random_ghost_navigation/broad8_rollout` seed `100002514`: 5,680 decisions,
  return `34,300.0`).
- **199/199 cross-platform (macOS arm64 vs GitHub Actions Ubuntu x86-64) full-episode parity**:
  across all 15 completed 20-seed evaluations on `ubuntu-24.04` (300 episodes total),
  all **199 of 199** episodes that had previously completed on local macOS (`arm64`,
  Python 3.12.14) produced **identical decision counts, native frames and returns** on
  GitHub Actions Ubuntu (`x86_64`, Python 3.12.3), including stochastic
  `random_ghost_navigation` and `early_bear` modded episodes, and all 300 episodes
  finished with **0 execution failures and 0 policy timeouts**.

## 3. Completed Remote Evaluations (15 / 15)

| # | Evaluation ID | GitHub Actions Run | Primary Mean | Median | Min | Max | Ends (`natural` / `cap`) | Cross-Platform Parity |
|---:|---|---|---:|---:|---:|---:|---|---|
| 1 | `mod-transfer-oct27-mspacman-base-fixed0-rollout` | [`44111637866`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44111637866) | 13,945.0 | 15,455.0 | 4,260.0 | 28,550.0 | 20 / 0 | 19/19 |
| 2 | `mod-transfer-oct27-mspacman-rgn-fixed0-rollout` | [`44111766562`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44111766562) | 56,257.5 | 57,270.0 | 30,240.0 | 85,720.0 | 20 / 0 | 5/5 |
| 3 | `mod-transfer-oct27-mspacman-base-a3` | [`44113394176`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44113394176) | 7,395.0 | 6,370.0 | 2,380.0 | 14,360.0 | 20 / 0 | 19/19 |
| 4 | `mod-transfer-oct27-mspacman-rgn-broad8-rollout` | [`44113428583`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44113428583) | 47,911.0 | 47,395.0 | 28,630.0 | 76,180.0 | 20 / 0 | 5/5 |
| 5 | `mod-transfer-oct27-mspacman-rgn-v412` | [`44113466558`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44113466558) | 44,054.0 | 48,650.0 | 15,260.0 | 61,680.0 | 20 / 0 | 5/5 |
| 6 | `mod-transfer-oct27-mspacman-rgn-broad8-free` | [`44113502762`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44113502762) | 41,823.0 | 40,945.0 | 5,940.0 | 77,520.0 | 20 / 0 | 5/5 |
| 7 | `mod-transfer-oct27-mspacman-rgn-a3` | [`44114569033`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44114569033) | 74,089.0 | 65,035.0 | 35,100.0 | 176,220.0 | 20 / 0 | 5/5 |
| 8 | `mod-transfer-oct27-mspacman-rgn-fixed0-free` | [`44115096511`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44115096511) | 142,149.0 | 87,795.0 | 51,700.0 | 633,680.0 | 18 / 2 | 5/5 |
| 9 | `mod-transfer-oct27-frostbite-base-broad8-free` | [`44117888798`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44117888798) | 420,006.5 | 514,175.0 | 43,240.0 | 539,700.0 | 15 / 5 | 19/19 |
| 10 | `mod-transfer-oct27-frostbite-base-broad8-rollout` | [`44117926107`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44117926107) | 488,493.5 | 535,025.0 | 59,540.0 | 728,810.0 | 20 / 0 | 18/18 |
| 11 | `mod-transfer-oct27-frostbite-early-bear-broad8-rollout` | [`44118311552`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44118311552) | 547,571.5 | 529,455.0 | 418,210.0 | 681,170.0 | 20 / 0 | 18/18 |
| 12 | `mod-transfer-oct27-frostbite-early-bear-v412` | [`44179853302`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44179853302) | 108,835.0 | 103,805.0 | 4,920.0 | 186,860.0 | 3 / 17 | 19/19 |
| 13 | `mod-transfer-nov16-mspacman-rgn-a3` | [`44179883596`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44179883596) | 62,326.0 | 63,970.0 | 23,580.0 | 113,650.0 | 20 / 0 | 19/19 |
| 14 | `mod-transfer-nov16-frostbite-early-bear-broad8-rollout` | [`44179912303`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44179912303) | 475,440.5 | 534,610.0 | 73,940.0 | 653,780.0 | 20 / 0 | 19/19 |
| 15 | `mod-transfer-nov16-frostbite-early-bear-v412` | [`44179942326`](https://github.com/miki5799/atari-policy-foundry/actions/runs/44179942326) | 100,917.5 | 111,270.0 | 4,870.0 | 163,610.0 | 4 / 16 | 19/19 |

## 4. Consolidated Primary Means Across Panels

Descriptive means of raw returns over the 20 paired native seeds per panel (`(n cap)`
marks episodes ending at the 800,000-native-frame horizon cap). Bold entries were
completed remotely on `ubuntu-24.04` in this campaign; all other entries are retained
from the original local runs without recomputation.

### 27 October panels (54 / 54 groups complete)

**Frostbite** (paired panel `100002488..100002507`)

| Condition | fixed0 Free | fixed0 Rollout | broad8 Free | broad8 Rollout | v4.1.2 | A3-family |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 147,585.5 (2 cap) | 66,278.0 (2 cap) | **420,006.5 (5 cap)** | **488,493.5** | 116,071.5 (16 cap) | 170,236.0 |
| `left_igloo` | 462.0 | 131.0 | 160.0 | 160.0 | 160.0 | 169.5 |
| `early_bear` | 77,673.5 (1 cap) | 132,033.0 (3 cap) | 333,969.0 (6 cap) | **547,571.5** | **108,835.0 (17 cap)** | 167,756.0 |

**Ms. Pac-Man** (paired panel `100002510..100002529`)

| Condition | fixed0 Free | fixed0 Rollout | broad8 Free | broad8 Rollout | v4.1.2 | A3-family |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 13,515.5 | **13,945.0** | 9,378.0 | 24,162.5 | 13,456.5 | **7,395.0** |
| `set_maze_1` | 17,159.0 | 15,240.5 | 10,205.5 | 47,001.5 | 14,610.0 | 8,662.5 |
| `set_maze_2` | 8,555.0 | 10,905.5 | 7,996.5 | 14,100.5 | 9,373.0 | 6,694.0 |
| `set_maze_3` | 7,533.5 | 9,196.0 | 5,144.0 | 9,729.0 | 8,085.5 | 6,825.5 |
| `set_maze_4` | 26,437.0 | 18,748.0 | 15,252.5 | 25,922.0 | 11,206.0 | 26,865.0 |
| `random_ghost_navigation` | **142,149.0 (2 cap)** | **56,257.5** | **41,823.0** | **47,911.0** | **44,054.0** | **74,089.0** |

### 16 November follow-up panels (18 / 18 groups complete)

**Frostbite subset** (paired panel `100002726..100002745`)

| Condition | broad8 Free | broad8 Rollout | v4.1.2 |
|---|---:|---:|---:|
| `base` | 452,223.0 (3 cap) | 479,990.5 | 117,451.0 (18 cap) |
| `early_bear` | 369,939.5 (5 cap) | **475,440.5** | **100,917.5 (16 cap)** |

**Ms. Pac-Man subset** (paired panel `100002544..100002563`)

| Condition | fixed0 Free | fixed0 Rollout | broad8 Free | broad8 Rollout | v4.1.2 | A3-family |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 11,506.5 | 15,322.5 | 10,668.5 | 27,387.0 | 13,911.0 | 7,908.0 |
| `random_ghost_navigation` | 132,419.5 (1 cap) | 55,307.5 | 45,117.5 | 45,782.0 | 46,030.0 | **62,326.0** |

## 5. Dynamic Local + Remote + Colab Queue

The canonical queue file is `.runs/_control/evaluation-queue.json` (protected by
`flock` on `.runs/_control/evaluation-queue.json.lock`):

- `tools/evaluate.py enqueue DIR ...` adds reserved evaluations to the shared list.
- `tools/evaluate.py pull [--remote RUNNER] [--local-window 02:00-08:00] [--batch]`
  atomically claims the next `pending` evaluation from the shared list for a
  triggered worker (local window, GitHub Actions, or `colab`).
- `tools/evaluate.py queue --remote ubuntu-24.04 --max-parallel 5 --local-window 02:00-08:00 --max-local 1`
  coordinates continuous remote execution (up to 5 concurrent Ubuntu runners) together
  with local execution during the idle `02:00-08:00` window (`caffeinate`-protected
  child subprocesses, yielding whenever a learner holds the local run slot).
