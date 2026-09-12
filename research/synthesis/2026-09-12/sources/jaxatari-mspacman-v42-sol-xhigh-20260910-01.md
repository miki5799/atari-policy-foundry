# Ms. Pac-Man v4.2 — completed independent run, 10 September 2026

Final result: **mean 1850.5, median 1670, IQM 1601** across all 20 reserved
seeds 1100000–1100019. Every episode ended naturally; no guards or failures.
Range 530–4510. Evaluation used 47893 additional native frames. Finished
2026-09-10 03:38:23.915135 UTC (05:38 CEST).

This is coordinator evidence, never input for an independent discovery capsule.
No extra evaluation, policy repair, restart or gameplay guidance was introduced.

## Contract and actual work

Fresh English GPT-5.6-Sol/xhigh context; source `141bfcd`, scaffold `179d639`.
Original-v4 architecture, manual/sensor, native first-split seed mapping, four-frame
action repeat, 7200-second/1M-frame allowance and protected folds were retained.
Sticky probability is zero and reset adds no NOOP frames. Native game randomness
remains. The documented STOP preflight is the separate interface repair.
Main reserved the final panel in `ab7954b`, before execution.

Learning ran from 02:14:35.116115 to 03:36:25.783349 UTC: **4910.667234 seconds
(81m50.67s), 901601 charged and completed native frames**. Learner exit was 0.
The retained 58 evaluation batches contain 374 natural development episodes;
these repeatedly reuse exploration seeds and are not 374 independent seeds.
Both model-validation and both promotion folds were consumed once.

The learner stopped voluntarily with 98399 frames and about 38 minutes remaining.
The supervisor's STOP-certificate requirement only applies with at least 10% of
frames and 600 seconds remaining. Therefore `stop_certificate_required=false`
and `stop_certificate_valid=false` mean the supervisor did not require/check it,
not that it rejected it. The learner separately reported successful local
`validate-stop`. The final three-seed isolation test deliberately crossed this
frame threshold. No time or frame exhaustion is claimed.

Actual CLI usage: 26230620 input tokens, of which 25722112 were cached and
508508 uncached; 87345 output tokens, including 35178 reasoning tokens.
Subsets must not be added again. Source: one `turn.completed` usage record.

## Learning and remaining difficulties

The retained MODEL/FRONTIERS and development events support these findings:

- Movement and buffered turns were modeled usefully. Fixed one/eight-decision
  prediction checks matched 13/14 targets; the miss was +10 pellet reward.
  These checks concern unused arrivals on exploration seeds, not broad held-out
  predictive accuracy. The complete-episode protected folds are separate.
- Public wall geometry plus remembered blocked actions removed persistent stalls,
  but pixel-level free space still includes paths that four-frame actions cannot
  execute. Uniform wall inflation harmed performance.
- Blue-ghost pursuit, warning-color detection, delayed pill consumption and
  separated power cycles learned useful reward mechanisms. A historical candidate
  earned a full 200/400/800/1600 chain and 5110 points on one exploration seed.
  For the selected policy, disabling pursuit reduced exploration mean from
  2408.75 to 1573.75. Immediate pill use reached 2352.5, with a higher median;
  the benefit of delaying consumption is small on this reused panel.
- Life-dependent left/right/left tie preference modestly improved the reused
  exploration mean. This is a tested heuristic, not evidence of general maze
  asymmetry or a reliably superior strategy across seeds.
- Multi-ghost corridor traps remain unresolved. A legal perpendicular escape can
  reverse after three pixels and oscillate. Escape commitment helped a particular
  failure but degraded exploration performance and was reverted.
- No first-maze clear or bonus life was demonstrated in development. Best selected
  progression still left 110 ordinary pellets. Incomplete action-level topology
  and local avoidance prevented reliable coverage and later-maze reward loops.
  Final result records contain scores/endings, not a separate maze-clear trace.

| Stage | Policy hash prefix | N | Mean | Median |
|---|---|---:|---:|---:|
| Model-validation 1 | 61cf9dc2 | 4 | 1535 | 1325 |
| Promotion 1 | a9a50527 | 4 | 1180 | 1130 |
| Model-validation 2 | 1b40cec1 | 4 | 1610 | 1640 |
| Selected exploration | 53e71a1d | 8 | 2408.75 | 1990 |
| Promotion 2 | 53e71a1d | 4 | 2132.5 | 2365 |
| Final panel | 53e71a1d | 20 | 1850.5 | 1670 |

Different protected stages have different seeds and sometimes different policies;
score changes between them are not paired causal improvements. The final mean
is 23.2% below selected exploration, consistent with limited transfer. The learner's
intermediate statement of four 3000+ selected exploration games is a counting
error: the retained returns contain three (4200, 3060, 4320).

## Comparison with v4 and v5.1

| Measure | Original v4 | v4.2 | v5.1 |
|---|---:|---:|---:|
| Natural final episodes | 20 | 20 | 100 |
| Mean | 6565.5 | 1850.5 | 1394.9 |
| Median | 4940 | 1670 | 1160 |
| IQM | 5496 | 1601 | 1167.2 |
| Actual learning frames | 753569 | 901601 | 138815 |
| Allowed minutes / frames | 120 / 1M | 120 / 1M | 45 / 500K |
| Sticky probability | 0.25 | 0 | 0 |
| Automatic startup NOOP frames | 0 | 0 | 0–120 |

v4.2's mean is **71.8% below v4**, despite matching the original allowance,
using more learning frames, preserving the original native seed mapping and
removing both sticky actions and the v5 startup confound. Thus this run does not
support an automatic discovery-performance gain from precise control. It also
shows that the earlier v5.1 budget/NOOP differences alone are not a sufficient
explanation of all observed weak no-sticky runs.

The strongest observable difference is the learned strategy: original v4's
connected pellet/corridor graph, graph-distance danger, risk-weighted routing and
power-chase handling unlocked maze progression (six of eight construction games
cleared maze one) and bonus lives. v4.2 remained dependent on local pixel routes,
reactive escape and inconsistent ghost chains. Easier action execution did not
ensure discovery of these higher-value mechanisms.

This is one independent coding run per condition, with different learned policies
and final panels; it cannot estimate the causal effect of sticky actions, nor
prove that sticky actions help. v4's result is the separately labeled authorized
post-hoc evaluation after its historical STOP-schema failure. No ALE-equivalence
claim is made. Prior comparison evidence is on `mspacman-v5.1@8856d86` in
`research/jaxatari/runs/jaxatari-mspacman-v51-sol-xhigh-20260908-01/COMPARISON_V4.md`.

## Integrity and archive

Frozen policy: `frozen/policy.py`, 17036 bytes, SHA-256
`53e71a1d5626c359623afdfb3c88fb1e81bccf9d2a8f001f28a551dd1e75a486`.
Post-run read-only audit verified all **4244 selected runtime files**, 55 package
versions, Python version/executable, upstream commit, frozen research hashes,
freeze/runtime-manifest hashes and the identical capsule/frozen policy. All
20 individual seed records exactly match `result.json`; aggregates were recomputed.
No broker training errors were found. Retained CLI stderr includes two rejected
patch attempts, two stream reconnects, two denied filesystem operations and startup
state-database fallback warnings; the learner recovered and exited 0. These are
not silently discarded or classified as failed game episodes. The audit does not
hash all dependency files or the whole OS image.

`verification.json`, `result.json`, `status.json`, `frozen/`, `usage.json`,
`development-batches.json`, `training-events.jsonl` and `runtime-before.json`
retain compact evidence. `final-panel-consumption.json` preserves the supervisor's
consumed-before-first-episode record. `raw-artifacts.json` locates and hashes the
large local lossless logs/history; those remain ignored by Git. `archive.py`
reproduces the audit with the pinned Python and retained raw evidence, consuming
zero game frames. `archive-manifest.json` hashes retained supporting artifacts.
