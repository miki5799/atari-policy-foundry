# Selected policy and evidence

Final `policy.py` equals `candidate_v52.py`; frozen hash
`787ef8f62577354ef00a28ebdd3ab7d10779ddf4890329008e4de20d93853565`.
The entry provides `make_policy()`, `act()` and `reset()`, uses standard-library
modules and instance memory only, and was evaluated in the isolated worker.
Root entry evaluation on seeds 20–23 has the same source hash as evaluations 0–19.

## Matched complete episodes

Explicit adaptive seeds 0–23, identical 30,000-decision guard, all native game-over.
Repeated deterministic episodes are deduplicated; no hidden final data were used.

| Source | Mean | Median | Minimum | Maximum | Complete |
|---|---:|---:|---:|---:|---:|
| Original baseline v1 | 1,799.58 | 1,170 | 460 | 5,960 | 24 |
| Previous winner v22 | 6,638.33 | 5,615 | 2,750 | 16,870 | 24 |
| Selected v52 | 6,960.42 | 6,350 | 2,750 | 16,870 | 24 |

Versus baseline:22 gains,2 losses,0 ties,0 incomplete,mean delta +5,160.83.
Losses:seed 1 2,750 versus4,000 and seed 6 3,420 versus4,120.
Versus v22:6 gains,2 losses,16 ties,0 incomplete,mean delta +322.08.
Changed-seed deltas:2 +590;5 −720;7 +1,940;12 +6,910;13 −5,900;
14 +2,550;15 +340;18 +2,020. The large seed 13 regression remains a counterexample.

VALIDATION.json retains every seed, guard, hash, job ID and history token.
`final_metrics.py` reconstructs it from stored full/broad/new/final v1 and v22
reports, and canonical/broad/new/final v52 reports. All matched guards are30,000.

Ordinary-pellet count rises by more than 50 at seed 3 decisions 765/1614,
seed 11 decision 852,seed 12 decision 850,seed 17 decision 869. This supports five
maze completions in four episodes and a third-maze arrival. MAZE_PROGRESS.json
and compact traces preserve the observable rule and events.

## Controller and repair evidence

The policy derives a graph from observed walls and filters pellets onto it.
It remembers blinking power pellets and observed movement, buffers turns, and
uses Dijkstra search to balance food, fruit and blue-ghost targets against ghost
distance and route travel. Energizers gain priority under danger. v52 anticipates
a colored ghost near the chamber exit using its public position. The short exit
motion contrast supports local kinematics, but does not explain all return changes:
different routes, native random continuations and memory during pauses may contribute.

Five reproducible action-prefix recipes and versioned predicates remain in
`repair_cases.json` and `repair_tests_v1.py`. Final paired report:
`repair_candidate_v22_vs_candidate_v52.jsonl`.

| Case | v22 / v52 | Final local return | Decisions |
|---|---|---:|---:|
| Off-center turn | pass / pass | 700 | 60 |
| Tunnel loop | pass / pass | 220 | 60 |
| Post-power interception | pass / pass | 370 | 60 |
| Respawn turn phase | pass / pass | 160 | 60 |
| Nearby flashing ghost | pass / pass | 1,660 | 23 |

Zero unknown/setup mismatches. First four tests require survival and progress
for 60 decisions. Final case requires capture-sized reward within 16 decisions
then 20 decisions of safe handoff; success occurs at decision 3. New-policy memory
is observation-prefix conditioned, not proof it naturally reaches that state.
Separate full episodes verify reset-to-game-over behavior.

Predeclared multiple-action rankings through `repair.test_decisions` tested turns,
wrap, interception, reversal phase, WhiteGhost capture, portal safety and emergence.
MODEL.md summarizes correct and rejected predictions with exact report references.
Local improvements alone did not justify promotion.

## Portfolio and limits

Recorded background jobs: 66 over 43 distinct frozen hashes; 65 completed,one
cancelled wrap-loop experiment. Of 336 job episodes, 335 reached game-over and
one is cancelled/incomplete. Other short trials/local branches are additional work.
JOB_AUDIT.json confirms terminal results for every recorded job.

Directional ghost models, larger safety margins, hard safety gates, multi-food
planning, reversal memory, energizer thresholds, frightened timers/WhiteGhost
targeting, safe portals/active waiting and ghost density were investigated.
Several won narrow or local contrasts but lost broader episodic mean. Failed
sources, incumbent sources and prediction reports are retained. The last v57
density probe gave three ties and a 50-point loss on four matched seeds.

Later mazes, precise expiry and longer interception remain underexplored. No
optimality, universal portal safety or native-model correctness is claimed.
Time and history reserve limit another broad learning cycle despite abundant
native frames. STOP.json and FINAL_RESOURCES.json record the numerical balance
and expected-benefit rationale. HNS and lack of unused seeds are not stop criteria.
