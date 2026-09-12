# Frozen v4 policies without sticky actions — completed 11 September 2026

Both original-v4 policies retain strong returns without sticky actions. The first
policy scores **4901** versus **5389** with stickiness on the same fresh seeds
(-9.1%); the new replicate scores **5523** versus **5560.5** (-0.7%). All 80
predeclared episodes ended naturally, with zero failures, censors or retries.

## Paired results

Each row uses the same 20 seeds, 1300000–1300019. Policies were frozen before
opening the panel; the sticky control was also predeclared before execution.

| Frozen policy | Sticky probability | Mean | Median | IQM | Range |
|---|---:|---:|---:|---:|---:|
| First original v4 | 0.25 | 5389 | 5730 | 5342 | 2500–8730 |
| First original v4 | 0 | 4901 | 4725 | 4847 | 1440–8050 |
| New original-v4 replicate | 0.25 | 5560.5 | 5770 | 5639 | 3070–8200 |
| New original-v4 replicate | 0 | 5523 | 5840 | 5598 | 3080–8850 |

No-sticky minus sticky paired mean differences are -488 and -37.5 points.
The first policy improves on 9 seeds and worsens on 11; the replicate improves
on 12 and worsens on 8, with no ties. Gains and losses vary substantially by seed.
Descriptive paired 95% bootstrap intervals (100000 resamples of the 20 seed pairs)
are [-1368.5, 369.0] and [-936.5, 794.5] points. Both include zero; these data
neither establish a population-level advantage nor prove equivalence. Bootstrap
uncertainty concerns these two frozen policies, not independent discovery runs;
the intervals are unadjusted for the two policy comparisons.

## Interpretation

Removing sticky actions does not cause either strong v4 policy to collapse to
the previously observed v4.2 level. In particular, the replicate transfers with
almost unchanged sample mean, while the first policy has a moderate sample loss.
This weakens the proposed explanation that random sticky timing is necessary for
high performance of these policies. It strengthens the hypothesis that the weak
v4.2 outcome involves discovery, policy architecture or selection rather than a
low attainable return imposed by no-sticky control.

It does not explain why discovery diverged. Both tested policies were developed
with sticky actions; training-time effects on exploration or robustness remain
possible. There are only two fixed policies and one seeded sticky stream per
native seed, with no sticky-stream resampling. Their actual trajectories diverge
between conditions even though native initialization matches. No action-level
causal diagnosis or maze-progression audit was performed in this evaluation.

The v4.2 parent and continuation previously scored 1850.5 and 2378 on different
final panels. Those are descriptive reference values, not an additional paired
policy comparison here. Likewise, use this experiment's sticky controls (5389 and
5560.5), not the older unpaired final means (6565.5 and 6062), for the ablation.
The first v4 policy's original final evaluation remains labeled user-authorized
post-hoc following a STOP-schema failure; this new evaluation does not rewrite it.

## Execution and integrity

Execution: 13:56:33.538698–14:02:11.380667 UTC, 337.84 seconds (5m37.84s),
313394 native evaluation frames. No training frames or learner were started.
Two concurrent episode subprocesses; each used the existing clone-free
`final_episode` and a fresh sandboxed `PolicyProcess`. Limits were 200000 decisions
and 7200 seconds per episode; neither limit censored a game. No seed substitutions,
policy edits, optional stopping or reruns. All individual results remain retained.

Exact frozen source hashes:

- First v4: `5c6422f58e754217777166a1db3cbac066ccd0cb34f86249192618de9188272c`.
- New v4: `3f0e52f626ae378ea8d4cbba50b5c253acd46abe4933c61e11b1f6fa24c59d53`.

No-sticky runtime is v4.2 base 296473f, sticky runtime original-v4 source retained
at 7c0d394. Both use CPU, the same pinned upstream game, natural seed mapping,
public-object sensor, four-frame repeat and zero NOOP starts. The sensor,
projection, policy worker/isolation files and final_episode AST were verified
identical. Runtime class methods match except reset; the top-level transition
removes sticky sampling/state. The complete control change is runtime-control.diff.

Actual sandbox load/reset preflight consumed zero game frames. 4244 selected
runtime files per condition and 55 package versions were frozen and verified
again before launch and after completion. 4207 shared-path files matched across
conditions; interpreter hash/version and upstream commit matched. Both policy
copies and archived source files retain their original hashes. The selected
source/asset/runtime closure is verified, not every dependency file or full OS.
`analyze.py` independently matched all 80 individual records to result.json and
recomputed all reported aggregates. It performs no gameplay.

Reservation was committed on this branch at e288e54 and canonical main at 7b6912a
before any episode. Freshness review covered canonical main, 56 reachable
heads/remotes and 302 retained records in the mirror and relevant source repos;
no recorded candidate-seed matches, without a claim about unrecorded external use.
The complete 80-task factorial was marked consumed before its first episode.

## Evidence

`config.json`, `freeze.json`, `reservation.json`, `consumption.json`, `policies/`,
`episodes/`, `result.json`, `analysis.json`, `control-verification.json`, runtime
manifests and `archive-manifest.json` retain the design and results. `evaluate.py`
is the frozen harness and refuses replay once consumed; its `audit` mode only
rechecks retained results/runtime. `analyze.py` is read-only with respect to the
game and writes independently verified aggregate/bootstrap output. No automation
was restarted; both learning runs and this evaluation are complete.

## All paired scores

| Seed | First v4 sticky | First v4 no sticky | New v4 sticky | New v4 no sticky |
|---:|---:|---:|---:|---:|
| 1300000 | 3630 | 1440 | 5920 | 5780 |
| 1300001 | 5950 | 3460 | 6630 | 3290 |
| 1300002 | 8090 | 3210 | 5130 | 5930 |
| 1300003 | 5990 | 6570 | 5540 | 6370 |
| 1300004 | 7540 | 8050 | 3070 | 5060 |
| 1300005 | 8490 | 5940 | 3300 | 4270 |
| 1300006 | 2840 | 3940 | 5710 | 5900 |
| 1300007 | 8730 | 6890 | 4870 | 7240 |
| 1300008 | 3480 | 5880 | 7120 | 7150 |
| 1300009 | 5300 | 4510 | 5960 | 6010 |
| 1300010 | 6890 | 6750 | 4680 | 3260 |
| 1300011 | 6590 | 6020 | 8200 | 3590 |
| 1300012 | 6480 | 3680 | 8170 | 7310 |
| 1300013 | 2500 | 4940 | 6610 | 8850 |
| 1300014 | 3600 | 3780 | 6880 | 4610 |
| 1300015 | 2590 | 4110 | 3530 | 4550 |
| 1300016 | 3210 | 3310 | 6140 | 5500 |
| 1300017 | 3550 | 6190 | 4520 | 6440 |
| 1300018 | 6820 | 4100 | 3400 | 6270 |
| 1300019 | 5510 | 5250 | 5830 | 3080 |
