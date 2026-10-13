# Kangaroo policy selection

Final entry: `policy.py`, identical to candidate v10. SHA256: `586c97e5986362a53b2dc8cc615c36029abf97c72099043128f5392c0203bed6`. The single 6.4 KB source uses public objects, instance memory for ladders/platform waypoints, respawn and screen-transition handling, and pulsed punches toward nearby monkeys. It imports no external resources.

## Observed results

| Policy | Seeds | Decision guard | Observed return per seed | Outcome |
|---|---|---:|---:|---|
| Initial v1 | 0–3 | 10000 | 200 | Game over |
| v3 | 0–7 | 20000 | 2700 | Game over |
| v5 | 0–7 | 20000 | 3900 | Game over |
| v7 | 0–7 | 20000 | 4400 | Game over |
| v8 | 0–7 | 20000 | 4700 | Game over |
| Selected v10 | 0,1,8–23 | 20000 | 99500 | Decision guard |
| Selected v10 | 0,1 | 100000 | 496300 | Decision guard |

The intermediate promotions have matched complete-episode comparisons. The selected policy greatly exceeds their observed total return while remaining alive, but its episodes are censored: complete-episode expected return was not measured. `comparison_v8_v10_long.json` correctly reports two incomplete pairs and no complete-pair mean. Sampled public life counts remain two through decision 100000. Identical trajectories across tested development seeds are adaptive evidence, not independent confidence estimates. HNS was not computed from an invented normalization.

## Experiments and counterexamples

- Early ladder entry avoids the original coconut encounter. Respawn and topology-change memory repairs prevent stale climb/stair commitments.
- Held RIGHTFIRE loses a life at the upper-monkey encounter; pulsed RIGHTFIRE/RIGHT preserves lives and scores 400 in the matched branch. Threat-triggered punching improves matched full returns further.
- The first jump/platform model made wrong predictions. Stationary jumps do not produce lasting ascent on the third-screen middle platform. A short right-left turn does; a longer turn encounters a coconut. Ranking predictions were declared before each branch and retained with their errors in the decision reports.
- The 20-waypoint sweep contains both surviving and naturally terminating variants. The incumbent was retained through unsuccessful trials.
- Bell experiments visibly replenish 200/400 fruit, but naive farming introduces projectile deaths. Walking bell farming returns 1200; its low-apple jump repair returns 2400. Simple extra-fruit jump policies return 600, 20400 or 20700 and lose all lives. None replaces v10.
- At the saved low-apple arrival, jumping preserves life while punching, ducking, waiting and retreating fail. v11 fixes that case and matches v10 at guard 20000 on seeds 0,1. It has no observed natural return improvement and lacks the incumbent's broader/longer evaluation, so it was not promoted.

`cases.json`, `repair_tests_v1.py`, versioned policy sources and the JSONL reports form the executable counterexample collection. The selected policy passes the five original contracts. It fails the sixth case, a low-apple arrival induced by bell-farming exploration; that counterexample is retained explicitly. v11 passes all six in `repairs_v10_v11.jsonl`. Replayed setup digests matched, and unknown outcomes are never counted as passes.

The completed one-decision start-delay comparison ties at 99500 for v10 and v11. The two-decision pair was interrupted by storage failure; later stress trials are unknown. A loop-variable naming mistake in the stress driver also submitted some repeated sources after the first four submissions. Those repetitions supply no additional evidence. The executed driver is retained as `phase_stress_executed.py`; the reusable driver has been corrected without rerunning it.

## Finalization and stopping

The public history quota reached 536870886 of 536870912 bytes. Further evaluation/reset work failed, and the broker canceled the stress sweep. There are zero live sessions and checkpoints and no documented public history deletion operation. About 4254 seconds and 15.995 million native frames remained at finalization, but the storage bound prevents using them. No permissions or broker controls were altered.

The final source hash matches its isolated evaluation submissions. Source capture, action-domain checks over retained observations, reset and deepcopy checks passed. These final local checks add no simulator evidence. `final_manifest.json` and `STOP.json` preserve source identity, budgets, censoring and unresolved mechanisms. Safe fruit farming, broader projectile perception and very late hazards remain uncertain; further read-only work cannot validate them.
