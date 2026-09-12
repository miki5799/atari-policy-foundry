# Original-v4 Ms. Pac-Man replicate — completed 11 September 2026

Final **mean 6062, median 6025, IQM 5887**, range **3220–9800**, on all 20
reserved seeds 1210000–1210019. All episodes ended naturally; zero final guards
or failures. Evaluation used 85431 additional native frames. Finished at
12:36:09.538688 UTC (14:36 CEST). No coordinator gameplay intervention, extra
policy evaluation or replacement run was performed.

## Original-v4 contract and actual work

Fresh independent English Sol/xhigh context, original production source 93f07da,
CPU, sticky probability 0.25, action repeat four, no NOOP startup and original
native seed mapping. Runtime, supervisor, sensor, broker, evaluator, manual and
nine capsule inputs were unchanged. Exported RUN.md only disclosed the existing
exact STOP schema before launch; the historical original-v4 format defect was
not allowed to recur silently. This is a documented input clarification, not a
byte-identical prompt replication. Main reserved the panel before execution in
8ef86a7. Actual selected-Python/source-denial preflight passed before the clock.

Learning ran from 11:33:31.264515 to 12:34:04.912852 UTC: **3633.648337 seconds
(60m33.65s), 586183 charged/completed native frames**, from 7200 seconds / 1M
frames. Learner exit 0; all protected development folds consumed exactly once.
STOP was required and validated. The learner voluntarily stopped with about
59m26s and 413817 frames remaining, citing exhausted protected folds and the
risk of selecting increasingly narrow variants on reused seeds. Time/frame
allowances were not exhausted. Listed structural follow-up experiments were
not carried out by the coordinator.

Actual CLI usage: **21543404 input tokens**, including **21285504 cached**
(257900 uncached), and **99280 output**, including **41214 reasoning** tokens.
Counts come from one `turn.completed` record; cached/reasoning counts are subsets.

## Learned capabilities and limitations

Retained public learner evidence supports useful wall/pellet routing, removal of
spurious narrow routes, one-action swept collision prediction, route exclusions,
power-pellet staging based on ghost count and remaining lives, and edible pursuit.
Broad geometry/trajectory overrides and globally tighter safety rules were often
rejected because they worsened complete-episode returns.

The life-aware/count-aware lineage scored 5290/10720/4810/9690/7860/3010/15500/6460
on eight reusable seeds: mean **7917.5**, median **7160**. The learner reports
bonus-life HUD increases and later-maze evidence in high development episodes,
including dot/power replenishment and more than one maze's rewards. Maze IDs are
not public, so later-maze progression is inferred from those public trajectories,
not privileged native state. The final panel has no score above 10000; development
bonus-life demonstrations must not be described as final-panel bonus-life events.

Remaining limitations are incomplete collision topology from wall rectangles,
long-horizon multi-ghost traps, hidden frightened duration/identity, inconsistent
fourth-ghost captures and no demonstrated stable later-maze loop. A local branch
improvement did not necessarily improve full episodes: reducing route exclusion
from 32 to 24 helped one branch but regressed the eight-seed portfolio.

| Protected fold | Candidate hash prefix | N | Mean | Median |
|---|---|---:|---:|---:|
| Model-validation 1 | 4ae2885c | 4 | 8587.5 | 8810 |
| Promotion 1 | 4ae2885c | 4 | 6772.5 | 6620 |
| Model-validation 2 | 6fd583d9 | 4 | 6437.5 | 6325 |
| Promotion 2 | 6fd583d9 | 4 | 4697.5 | 4460 |
| Final evaluation | 3f0e52f6 | 20 | 6062 | 6025 |

The final policy was chosen after protected folds were exhausted. Those protected
scores belong to ancestors and do not validate the exact final policy. Its first
untouched complete panel is the final evaluation. The 7917.5 eight-seed result
used hash 214b30fe; the final 3f0e52f6 only extracts the literal emergency distance
27 into class constant ESCAPE_DISTANCE=27. The exact source diff is retained.
One final standalone seed reproduced 5290; no full eight-seed rerun of the final
byte hash is claimed.

There were **39 completed development batches / 134 natural episodes**, zero
recorded broker request failures and no development guards. Repeated exploration
seeds are not independent replicates. CLI stderr retains a malformed logs-db
startup warning, state-db fallback warnings, two denied filesystem operations,
a stream reconnect and a rejected patch. The learner recovered and exited 0.
The learner also records a local command timeout that lost the report of longer
branches; their execution must not be reinterpreted as a successful measured test.

## Comparison with retained runs

| Final metric | Original v4, first run | Original v4, replicate | v4.2 continuation |
|---|---:|---:|---:|
| Mean | 6565.5 | 6062 | 2378 |
| Median | 4940 | 6025 | 2125 |
| IQM | 5496 | 5887 | 2239 |
| Natural final episodes | 20 | 20 | 20 |
| Learning frames | 753569 | 586183 | 570771 new; 1472372 cumulative |

Compared with the first original-v4 result, the replicate mean is **7.7% lower**,
median **22.0% higher**, and IQM **7.1% higher**. It reproduces broadly strong
performance with another independently discovered policy. The first v4 final
was separately authorized post-hoc after its original STOP-schema failure;
this replicate completed through the original supervisor without that failure.

The replicate is substantially stronger than the completed v4.2 continuation,
but these runs differ in learned policy, ancestry and final seed panels. This is
not a causal estimate that sticky actions help. Both original-v4 runs discovered
higher-value reward/progression mechanisms; why no-sticky discovery failed to
match them remains unresolved. Concurrent CPU use can affect wall-time throughput.
All scores concern the declared JAX-specific public observation; no ALE equivalence.

## Integrity and retained evidence

Final `frozen/policy.py`: 27977 bytes, SHA-256
`3f0e52f626ae378ea8d4cbba50b5c253acd46abe4933c61e11b1f6fa24c59d53`.
Read-only audit verified **4244 selected runtime files**, 55 package versions,
Python executable/version, upstream commit, freeze/runtime/research hashes and
identical capsule/frozen policy. All 20 individual seed records match result.json;
mean/median/IQM were independently recomputed. This is the declared selected
closure, not every dependency file or the full OS.

Compact evidence: result/status/verification/usage JSON, frozen research artifacts,
training-events.jsonl, development-batches.json, final-panel-consumption.json,
runtime-before.json and learner stderr. `candidate-snapshots/` retains the two
protected ancestors and the eight-seed best from trusted snapshots; their absence
from the learner's own portfolio does not mean trusted snapshots were absent.
`exploration-to-final.diff` identifies the final constant extraction.
`raw-artifacts.json` locates/hashes larger local lossless histories. `archive.py`
reproduces audits without executing games. This run and the v4.2 continuation are
both complete; neither should be reopened automatically.
