# Findings

- Public reset: player (23,148), four platform levels at y=172,124,76,28; screen-one ladders x=132,20,132. The player normally stands at y=148,100,52,4.
- Baseline v1 routes to ladders and holds FIRE: returns 200, game over, on seeds 0–3 (586 decisions). Its climb memory survives death incorrectly.
- Earlier ladder entry and respawn handling (v2) return 400 on the same seeds, but x=126 cannot enter the x=132 ladder while x=127 can. Entry tolerance 5 is safer than 6.
- Exact second-ladder branch at step 184: holding UP, pausing 20 decisions, and a short backoff all lose a life to the falling coconut. Predeclared ranking predictions were mostly unknown; optimistic waiting prediction was wrong. Earlier arrival from reset avoids the encounter.
- Exact upper-monkey branch at v2 step 255: 50 RIGHTFIRE decisions lose a life and score 0; alternating RIGHTFIRE/RIGHT preserves lives and scores 400; diagonal jump RIGHTFIRE preserves lives and scores 200. FIRE timing is therefore a promising mechanism; the internal reason is unobserved.

Evidence: baseline_v1_0_3.json, candidate_v2_0_3.json, ladder_decisions.json, monkey_decisions.json. Cases and versioned policy sources are retained locally.

- v3 completes screen one, return 2700 on seeds 0–7 with guard 20000; v5 completes screen two without losing a reserve life, return 3900 on seeds 0–7. All episodes naturally terminate later. Seeds so far produce identical observed trajectories; these remain adaptive data.
- Screen two: diagonal jumps ascend the lower staircase, then traverse left to the second short ladder, then right/left/right across raised platforms. v4 turned left during a jump apex before reaching the ladder and failed; v5 uses later positional waypoints.
- repair.py collection and repair_tests_v1.py: v3/v5 both pass ladder and monkey cases; v5 passes the second-screen case while v3 fails (local +1600). The third-screen cases remain counterexamples, not passes.
- Third-screen stationary jump model h2 was wrong on 9 ranked pairs. After the long lower ladder, stationary UP/no FIRE/held FIRE/pulsed FIRE all settle at y84; moving left picks a fruit but does not settle higher. Jump apex alone is not lasting ascent.
- v7 reaches the middle third-screen platform area and returns 4400 on seeds 0–1. A monkey catches it around x123 before it reaches the right ladder. v8 tests threat-triggered punching instead of firing while distant.

- v8 returns 4700 in all seeds 0–7; matched complete-episode gains over v7 are +300 per seed. Its third-screen contracts still fail.
- v10 adds a short right-left middle-platform turn and the three upper ladders; all five original cases pass. Exact ranking h3 finds short zigzag preserves life while direct traversal and a longer left turn die; long-turn prediction was wrong.
- v10 isolated results: seeds 0,1 return 99500 at guard 20000, and 496300 at guard 100000. These are censored episodes, not complete-episode wins. Seeds 8–23 return 99500 at guard 20000. Sampled Lives HUD remains 2 through decision 100000. Do not claim complete episodes or independent seed evidence for these runs.
- Route sweep: many middle waypoints survive 20000; too early/right/left turns fail. All variants and failures are preserved in route_search_summary.json.
- Bell loops replenish 200/400 fruit, but blind repeated jumping loses a life. Walking bell_farm fails full episodes at 1200 and regresses on the upper-monkey case. A low thrown coconut at y73 causes that case's death, while its source monkey remains >22 pixels away.
- Low-apple ranking: at exact step292 arrival, UP/UPRIGHT avoid death over 16 decisions; RIGHTFIRE, DOWNRIGHTFIRE, NOOP/FIRE and retreat fail. v11 tests a low-projectile jump reflex; it is not yet promoted.
- Extra simple fruit jumps fail full episodes: low-only 20400, high-only 20700, both 600, compared with v10's guard-limited 99500. Local fruit rewards do not justify replacing v10.

- Final selection remains v10 (`policy.py`, hash in final_manifest.json). Eighteen development seeds (0,1,8–23) survive guard 20000 with return 99500; seeds 0,1 survive guard 100000 with return 496300. Complete-episode expected return remains censored.
- v11 passes all six repair cases and ties v10's first two 20000-decision episodes. It has no natural return gain and could not receive broader/longer validation before the public history store filled; do not promote it on its local gain alone.
- The selected policy passes the five original cases and fails the sixth off-policy bell/low-apple case. That failure is retained, not relabeled.
- Storage reached the 512 MiB public-history bound at 4004531 charged native frames, with roughly 72 minutes left. Sessions and checkpoints are zero; there is no documented way to release histories. Further trials are blocked/unknown. STOP.json records the early-stop reason and remaining resources.
- Start-delay stress: delay1 completes and ties; delay2 is storage-canceled. A driver loop-variable naming bug caused some later repeated submissions, mostly zero-step storage failures. These are not additional independent evidence. The original executed source and corrected reusable source are both retained.
