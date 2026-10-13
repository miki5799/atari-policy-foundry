# Frostbite public learning log

Only capsule documentation and public observations/transitions were used.

Observed mechanics:
- A vertical jump takes about eight decisions (32 native frames). Landing player top y values are shore 56 and ice rows 84, 109, 134, 159. The arc is asymmetric: down initially rises only about 6 pixels, up about 30.
- Landing on a white row colors the whole row blue and adds one igloo block. After all four are blue, all become white. IglooProgress caps at 16.
- Gaps cause an immobile drowning interval, then a life decrement roughly 15 decisions later. Hazard contact can immobilize/push the player for longer; a reward on the collision landing does not demonstrate survival.
- Igloo entry works near player x=122 on shore with UP. Player then moves upward/disappears; igloo progress counts down with reward, followed by temperature reward and a fresh level. Do not mistake this countdown for lost construction.
- Lives HUD starts at 3 and still permits play at 0. An extra life appeared after passing 5000 points.
- Ice widths alternate between 24 and 12 across early levels. Rows alternate horizontal direction. Visible groups have a large gap, so some adjacent-row jumps cannot reach support.
- Bears appear by the fourth completed-level approach and intercept walking from the middle of shore to the entrance. Respawn with a complete igloo does not make walking right safe.

Retained source versions and evidence:
- incumbent_v0.py: geometry-reactive baseline. Seeds 0,1 both complete at return 160 (baseline_v0.json).
- incumbent_v1.py: jump phase memory and entry. Matched seeds 0,1 return 2860,6270; broader seeds 2..7 return 4810,3320,2720,2530,3440,2920. All game-over episodes.
- candidate_v2.py: forecasts ice and hazard displacement from observation history, aims at support outside hazard proximity. Seeds 0,1 return 5620,5940 (one gain, one loss). On seeds 2..7 it gains in every pair, mean delta 1930; broad_v2_comparison.json retains per-seed results. Current incumbent after this broader check.
- candidate_v3.py: experiment with reachability gating, waits, alternate vertical routes, and a right-side completed-igloo approach. Not promoted pending full matched episodes and local cases.

Executable repair evidence:
- cases.json and case_tests_v1.py version 1 retain bottom-gap and natural goose-row2-arrival recipes. run_repairs.py calls repair.run_cases with observation-prefix-conditioned policy memories.
- v1 and v2 pass the bottom-gap case; v1 fails and v2 passes goose-row2-arrival. See repair_results.jsonl. Local tests do not establish natural reachability or whole-episode quality.
- jump_decisions.json: predeclared ice-gap-v1 ranks right/left above straight from the same row-3 checkpoint. All three pair rankings observed correct, regret 0 on the tested alternatives. Utility combines return and -1000 per lost life; not long-term value.

Open hypotheses: insufficient horizontal reach and inaccurate edge margins explain many remaining drownings; waits/route changes may help. Bear-safe shore arrival needs a separate test. A jump planner could select landing points that preserve next-row reachability. Longer memory and more accurate motion estimates may improve narrow-floe levels.

Final selection and later evidence:
- policy.py is an exact source copy of candidate_v7a.py. Its matched isolated evaluation on seeds 0,1,7,8, all with a 50000-decision guard, completed naturally at returns 66940,35560,36630,39890. Mean 44755 versus incumbent v2 mean 5565; four gains, zero losses/ties/incomplete pairs, mean paired delta 39190. winner_comparison.json and candidate_v7a.py.eval.json are authoritative development evidence. These seeds are adaptive data, not hidden validation.
- Final controller retains jump/row memory, displacement forecasts, reachability waits/alternate jumps, and reactive landing steering. On completion it prefers upward travel. It takes a direct shore route without a bear; with a bear it aims at a narrow door interval and budgets bear movement during ascent/entry. On shore it corrects x before UP.
- candidate_v3 had broad regressions on seeds 7,8 and a decision-limited seed 10. v4e fixed upward completion routing and rightward bias but still had bear/door stalls. v5/v6 adaptive-speed variants generally hurt early complete returns and often stalled; they were not promoted. v7b/v7c less conservative bear models had censored episodes and were cancelled by the history storage limit; their isolated high seed-0 returns did not justify replacement.
- Horizontal-control fits from public v3 seed-10 history were about 1.9,2.2,2.5,2.9,3.4 pixels/decision over levels 1..5 after subtracting estimated floe drift. Cause remains imperfectly identified; the directly tested adaptive controllers did not improve full episodes.
- Door experiment v1 wrongly predicted x=126 would fail. Refined entrance-corridor-v2 tested offsets from x=122: observed x=120,122,124,126 enter, x=118,128,130 fail. All 21 predeclared pair rankings correct and regret 0 on these alternatives (entry_decisions_v2.json). Final policy aims at x=122..125 to tolerate semantic rounding.
- An ice-edge center-only model was falsified in 13 of 28 rankings (edge_decisions.json). At the tested row-4 landing, player x=63 departed safely, x=61 did not; left-side x=55 was safe and x=56 was not. Semantic ice rectangles are not an exact collision oracle. Do not replace this with an asserted native collision formula.
- A patrol/reflection hypothesis predicted bear x=128,138,110 at horizons 4,8,16 from seed-10 bear x=114 moving right; all three were observed exactly. The first decision utility/sequence design failed to distinguish the proposed alternatives reliably (all 3 rankings unknown; regret 100); it is not evidence of an improved entry decision.
- Once frozen at the far left after bear contact, eight action alternatives over 64 decisions showed no movement in their final 32 decisions. stall_decisions_v2.json is a tested failure of those rescue attempts, not proof no longer rescue can exist. The earlier stall_decisions.json used a poor movement utility and is superseded.
- Narrow 12-pixel floes visibly oscillate in pairs: public row-1 spacing in one later-level window alternated between 8 and 16 with about a 16-decision period. A pair-aware forecast, improved speed memory, next-jump planning and fish attraction remain useful hypotheses; none was sufficiently tested to replace the final winner.

Final repair evidence and limits:
- Four cases in cases.json use versioned case_tests_v1.py/case_tests_v2.py predicates. Against v6a, v7a passes all four, including door-overshoot-x127 and completed-igloo-row1-left. v6a passes the two earlier cases and is unknown at the horizon on the two entry goals. Unknown is not pass and these comparisons do not establish that policies naturally reach the same arrival. winner_repairs.json retains this exact successful suite.
- The subsequently requested run_cases comparison with retained v2 could not execute setups because public history storage was exhausted. It yielded unknown errors; repairs_incumbent_v7a.log and repair_results.jsonl retain that failure. The completed matched full episodes above remain valid.
- At finalization, limits() reported 536870812 / 536870912 public history bytes, with zero live sessions and zero checkpoints. New resets/steps failed with public history storage quota exhausted. The supervisor cancelled v7b/v7c evaluation jobs with retained partial histories. No quota bypass or outside access was attempted.
- STOP.json explains the hard storage stop despite remaining wall/frame budget. It records the promising untested alternatives and the limitations of the final evidence.
