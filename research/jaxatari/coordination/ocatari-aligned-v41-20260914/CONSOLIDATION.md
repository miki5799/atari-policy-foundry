# Balanced consolidation of JAXAtari v4.1

14 September 2026; development changes against 4a3b03f, no learner freeze.
Criterion: fewer concepts and change locations, direct reproducible experiments.
No Atari frames, learner calls or panels were consumed.

| Area | Decision |
|---|---|
| RPC | One response/error handler for status, sessions and evaluation jobs. |
| Public API | max_steps for execution limits; steps/return for measured work; baseline/name for both comparisons; history=cp.history for windows and memory replay. Scientific outcomes remain distinct from job status. |
| Configuration | One EXPERIMENT.json supplies defaults; root JSON only selects a game. Five duplicated game configs removed; folds read the same definition. |
| Supervisor | Remove cumulative continuation and repeated whole-install source/dependency manifests. Keep Git commit/dirty flag, run config, source-bundle freeze, reservations and actual sandbox preflight. No claim of unchanged dependencies. |
| Jobs | Save completed results in the existing SQLite store and retain only active jobs in scheduler memory. Remove manual result release and the 32-record lifecycle/quota. Preserve two workers, four active jobs, fair scheduling and bounded acknowledged history delivery. |
| Tests | Retain hidden/high-impact failure cases; remove nominal API and repeated historical checks. Shared session fixtures use the real Broker rather than a reimplemented budget model. |
| Old check scripts | Remove check.py, check_parallel.py and check_v3_native.py; their historical snapshots remain in Git. |

Execution loops were examined rather than forcibly merged. Interactive steps update
live restorable sessions per transition; isolated evaluations own independent runtimes
and send acknowledged history chunks to the broker thread. They already share Runtime,
frame reservation/settlement and history storage. A common execution engine would need
callbacks for both ownership models and different failure paths. The remaining repeated
row construction is too small to justify that coupling. No new engine/base-class or
plugin abstraction was introduced. The small scheduler itself remains; simplifying
its public lifecycle gives more benefit than hiding its queue/backpressure invariants.

| Measured source size | Before | After |
|---|---:|---:|
| Production Python, comments/blanks included | 2760 | 2669 |
| Test Python including shared fixtures | 1392 | 878 |
| Default/selector JSON configuration | 219 | 33 |
| Obsolete check scripts | 286 | 0 |
| Test methods | 66 | 31 |

Verification: 31/31 tests, no skips, including real isolated policy workers; five
fresh CLI-sandboxed exports with public imports and four denied source reads under
each Python command. Kept cases include restore ancestry/memory, immutable evidence,
failed-chunk accounting, global budget races, cancellation, backpressure deadlocks,
protected-fold consumption, policy source tampering, worker hangs and filesystem denial.

The scheduler comparison uses two concurrent jobs, four seeds each, 384 synthetic
steps per episode, and five repetitions per load case. It does not instantiate JAX,
Atari or a learner. Every history hash and native-work count matches across versions;
peak episode workers remain two. Baseline is a Git archive of 4a3b03f. The script runs
against each checkout's test substrate; results are in balanced_checks/benchmark.json.gz.

| Synthetic policy delay | Broker polling | Before steps/s | After steps/s | Median change |
|---|---|---:|---:|---:|
| none | 1 ms | 38872 | 39600 | +1.9% |
| none | 5 ms | 24172 | 24885 | +3.0% |
| 0.5 ms | 5 ms | 2549 | 2524 | −1.0% |

These exploratory measurements support similar throughput in the tested workloads,
not guaranteed Atari throughput, statistical equivalence or improved policy quality.
Intermediate checks are retained compressed. Public documentation remains detailed;
large context reduction is still a separate future ablation (I-09). No new version
suffix: JAXAtari v4.1 stays under development until an actual learning freeze.
