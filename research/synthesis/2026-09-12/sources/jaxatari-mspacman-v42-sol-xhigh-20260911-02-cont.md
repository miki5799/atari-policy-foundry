# Ms. Pac-Man v4.2 continuation — completed 11 September 2026

Final mean **2378**, median **2125**, IQM **2239**, range **890–5930**.
All 20 reserved seeds 1200000–1200019 ended naturally, with no final guards or
failures. Final evaluation used 58663 separate native frames and finished at
12:26:02.695418 UTC (14:26 CEST). No additional evaluation was executed.

## Contract, ancestry and budget

Fresh isolated Sol/xhigh context on unchanged v4.2 source 296473f. CPU, zero
sticky actions, no NOOP startup, original v4 seed mapping. The continuation
inherited only the parent's pre-evaluation policy 53e71a1d…e75a486 and sanitized
public learning notes. Parent final results/private histories were excluded.
Explore 0..7 remained reusable; protected folds 1220000–1220015 were newly
reserved, as was the final panel (main 8ef86a7). This is cumulative learning,
not an independent replicate.

Learning ran 11:33:31.471226–12:23:56.041121 UTC, **3024.569895 seconds
(50m24.57s)**. It used **570771 charged / 570575 completed new native frames**
from a 7200-second / 1M-frame allowance. It stopped voluntarily with about
69m35s and 429229 frames remaining; the supervisor required and accepted STOP.
The learner's reason was exhausted protected folds and the risk of selecting
further changes only on eight reused seeds. Time/frame budgets were not exhausted;
structural experiments listed in STOP remained unperformed.

Including the parent: **1472372 charged / 1472176 completed learning frames**,
**7935.237129 seconds (132m15.24s)** actual learning, from cumulative allowances
of 14400 seconds / 2M frames. Final evaluation frames are separate.

Actual continuation CLI usage: **18250963 input**, including **18002048 cached**
(248915 uncached), and **62096 output**, including **27961 reasoning** tokens.
Cached/reasoning values are subsets, not additional tokens. One retained
`turn.completed` record provides these counts.

## What improved and what did not

The inherited eight-seed baseline reproduced exactly (mean 2408.75). The selected
continuation 0e478b14…5c1926 reached mean **3286.25**, median **3160**, minimum
2330 on those same seeds; its final three-seed isolation check reproduced
5290/3250/2850. Public learner artifacts report mean survival rising from 596.5
to 847.25 decisions, using action-width clearance checks, projected route
exclusions, graph-based escapes and revised power-pellet readiness.

This was mostly survival/power-cycle improvement. Selected development episodes
still left 119–146 ordinary pellets; the parent progression frontier had reached
110. No maze clear or bonus life was demonstrated. The reported reward rate fell
from about 4.04 to 3.88 points per decision. An alternative demonstrated a full
200/400/800/1600 ghost chain but did not improve the eight-seed average.

An exact-checkpoint test falsified the claimed central-corridor escape: both
DOWN and RIGHT immediately lost a life at that arrival, with a ghost already in
the lower branch. The selected rule can change full trajectories beneficially
without validating that causal escape explanation. The learner retained this
limitation explicitly. No conclusions or suggestions were sent back by the observer.

All four protected folds tested the selected policy hash:

| Fold | N | Mean | Median |
|---|---:|---:|---:|
| Model-validation 1 | 4 | 1640 | 1770 |
| Model-validation 2 | 4 | 2427.5 | 2255 |
| Promotion 1 | 4 | 2100 | 2120 |
| Promotion 2 | 4 | 1810 | 1785 |
| Final | 20 | 2378 | 2125 |

Protected development mean over 16 games was 1994.375. A total of 28 completed
development batches contained 191 natural game-over episodes; reused seeds are
not independent replicates. One additional request failed with a PolicyError
after a learner edit; it is preserved separately, with the final charged/completed
accounting gap of 196 frames. CLI stderr retains startup logs-database corruption
and fallback warnings, two failed process-creation attempts and a denied filesystem
operation. The learner recovered and exited 0; these do not become final game failures.

## Comparison and limitations

| Final metric | v4.2 parent | Continuation | Descriptive change |
|---|---:|---:|---:|
| Mean | 1850.5 | 2378 | +28.5% |
| Median | 1670 | 2125 | +27.2% |
| IQM | 1601 | 2239 | +39.9% |
| Natural episodes | 20 | 20 | — |

The final panels differ, so these increases do not isolate a causal policy gain.
The matched reusable baseline provides evidence of improved training-set return,
while substantially lower protected scores show limited transfer. The result
remains far below original v4's separate final mean 6565.5; neither this cumulative
comparison nor the concurrently running fresh-v4 arm identifies a sticky-action
effect. Concurrent CPU use can affect wall-time throughput. No ALE equivalence.

Frozen learner reports retain historical sections and occasional summary errors.
For example, FRONTIERS lists fruit-priority mean 3028.75, while retained batch 17
reports 2528.75. Episode records and independently recomputed aggregates are
canonical; learner text is preserved unchanged, not silently repaired.

## Integrity and retrieval

Frozen policy is `frozen/policy.py`, 21733 bytes, SHA-256
`0e478b149a5e92b77a973def843f8029831d737162acae309a91b3fb8b5c1926`.
The read-only audit verified 4244 selected runtime files, 55 package versions,
Python executable/version, upstream commit, freeze/research-artifact hashes,
identical capsule/frozen policy and unchanged inherited baseline. All 20 seed
records exactly match `result.json`; mean/median/IQM were recomputed.
This checks the declared closure, not every dependency file or the full OS.

`verification.json`, `usage.json`, `result.json`, `status.json`, `frozen/`,
`inherited-policy.py`, `development-batches.json`, `training-events.jsonl`,
`final-panel-consumption.json` and `runtime-before.json` retain compact evidence.
`archive.py` reproduces these checks with the pinned interpreter and retained
raw data, consuming zero game frames. Large lossless raw histories remain local
and are located/hashed in `raw-artifacts.json`. The fresh-v4 arm remains separate;
this completed continuation must not be reopened automatically.
