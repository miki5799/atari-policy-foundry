# Seaquest public experiments

Only fresh capsule observations and manual hypotheses are used.

Baseline v1: always fire, collect nearest divers, surface at six or oxygen <9,
and avoid short predicted collisions using nearest-neighbor public tracking.
Full episodes, seeds 0–3, guard 10000: 3370, 1780, 7550, 1480.

Observed movement: 4 pixels per decision after refill; initial oxygen rises
2 per decision to 64. Underwater oxygen generally falls 1 per 8 decisions.
Player x clamps to [21,134], y bottom clamps to 141. Public boxes are not
assumed to be proven native collision geometry. Death has about 22–24 decisions
of animation before the Lives HUD decreases; frozen enemies can remain visible.

Candidate v2 changes only horizontal bounds in the prediction. Same full seeds:
13240, 7330, 9600, 6390; every seed improves. Broader comparison pending.
Executable cases are in cases.json, test version 1 in repair_tests_v1.py.
v2 has two pass/fail improvements and no pass/fail regression in three cases.
At left-edge arrival, predeclared bounds-v2 action ranking correctly predicted
LEFTFIRE worse than UPFIRE: utilities -980 vs 0, with UPRIGHTFIRE 80.
Two other pair rankings were declared uncertain. This is local evidence only.

Remaining mechanism hypotheses: wrong vertical bound causes bottom trapping;
facing away from pursuing threats and missile/lane misalignment cause avoidable
deaths; nearest-diver targets can lead to dangerous long chases or target switches.

v2 broader seeds 4–7: 4270,4020,5770,2060 versus v1
12730,3600,340,2020. One large regression is retained; aggregated eight-seed
mean improves from 4108.75 to 6585 (seven gains, one loss).

v3 corrects y bound to 141. Full seeds 0–3: 19030,27660,4250,14950;
seeds 4–7: 23610,2610,16440,7120. Seed 2 regression retained.

v4 adds lane aiming offsets for divers and stronger preference to face nearby
targets. Full seeds 0–7: 50420,63660,9640,25320,147700,32030,90280,38860.
All eight improve over v3, all complete at guard 10000. Saved three-case suite:
v4 passes every survival test; v3 failed left_edge_bottom. v4 is incumbent.
Observed missile x speed is 20 per decision, while emitted public missile y
tracks Player y+7 even after horizontal launch (collision implications unverified).

New counterexample: seed 2 v4 dies twice during oxygen refill at the surface.
The patrol moves left at 1 pixel/decision while player cannot move or fire during
refill. Surface arrival x81, patrol x123, oxygen8 is unsafe: patrol reaches x97
before refill finishes. A forecast over refill and delivery duration may improve
surfacing location. Test this mechanism before broad replacement.

Surface-v1 prediction test: from v4 seed2 step1600, direct ascent utility -960;
left and right offsets both 0. Both predeclared directional rankings correct;
offset tie uncertain. Two executable surface cases are in surface_cases.json.
v5 passes the partial-refill case where v4 fails; both pass the full-delivery case
(v5 local return 2400 versus 2460, so local reward alone is not a promotion claim).
The world pauses enemy horizontal motion during bonus/unload, then moves the
patrol during the roughly 32-decision refill. v5 only forecasts this moving span.
Same full seeds 0–3: v5 28780,75500,87620,68220 versus v4
50420,63660,9640,25320. Three gains and one loss; broader testing pending.

v5 broader seeds 4,5: 89830,139490 versus v4 147700,32030. Across six full
matched seeds v5 mean 81573.33 vs v4 54795; four gains and two losses. v5
becomes incumbent, with v4 sources/results preserved.

v6 adds bounded vertical forecasts for sharks from observed direction memory.
Full seeds 0,2: 86700,93400 versus v5 28780,87620. Remaining tests pending.
The bob-v1 predeclared four-action clearance test selected UP correctly:
final public rectangle clearances UP 3.1623, wait 2, DOWN 1, LEFT 1. Only
UP-vs-LEFT was a strict interval ranking; five other pairs were uncertain.
Important counterexample: both v5 and v6 FAIL the 80-decision survival test
from v4 seed2 step1100. More accurate local clearance is not a solved survival
mechanism, and whole-episode gains should not be ascribed to that case.

Final selection: reject v6 after six matched full seeds (two gains, four losses;
mean 66468.33 vs v5 81573.33, delta -15105). Keep policy.py exactly equal to
candidate_v5.py, packed evaluation hash
4a8603abaf78e1154e58011342ded88d0ce162d03060246bd37cb558c87d9885.

Final wider checks, guards 15000 on seeds 6–8 and 8500 on seed 9, all natural
game-over: 79870 (7236 decisions), 81070 (6897), 91920 (7297), 38000 (4903).
Across all ten v5 development episodes, mean return 78030 and median 80470.
These remain adaptive data, not hidden-panel validation.

Final v5 versus v4 run_cases check passes all three original contracts without
regression. A further natural arrival from v4 seed4 step2380 reproduces exactly
and changes a partial-refill FAIL to PASS; recipe in transfer_cases.json and
report in regression_transfer_v5.jsonl. The recorded local prefix is taken from
already observed saved public history, then independently replayed and digest-
checked by run_cases. No setup mismatch or unknown is counted as success.

Used 984991 of 1000000 native frames. Remaining 15009 cannot support another
candidate plus matched full episodes and broader validation. STOP.json retains
the stopping reason and alternative mechanisms considered. LEARNING_REPORT.md
and final_results.json contain the full concise final record.
