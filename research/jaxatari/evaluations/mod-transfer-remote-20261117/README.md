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
- **58/58 cross-platform (macOS arm64 vs GitHub Actions Ubuntu x86-64) full-episode parity**:
  across the first six completed 20-seed evaluations on `ubuntu-24.04`
  (`mod-transfer-oct27-mspacman-base-fixed0-rollout`: `13,945.0`;
  `mod-transfer-oct27-mspacman-base-a3`: `7,395.0`;
  `mod-transfer-oct27-mspacman-rgn-fixed0-rollout`: `56,257.5`;
  `mod-transfer-oct27-mspacman-rgn-broad8-rollout`: `47,911.0`;
  `mod-transfer-oct27-mspacman-rgn-v412`: `44,054.0`;
  `mod-transfer-oct27-mspacman-rgn-broad8-free`: `41,823.0`), all **58 of 58**
  episodes that had completed on local macOS on 27–28 October (38 in `base` and 20 in
  `random_ghost_navigation`) produced **identical decision counts, native frames and
  returns** on Linux x86-64, and all timed-out / unstarted seeds completed cleanly.

## 3. Dynamic Local + Remote + Colab Queue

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
