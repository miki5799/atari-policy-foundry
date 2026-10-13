The final entry is policy.py, byte-for-byte identical to the evaluated candidate_v7a.py. It uses only public objects and instance memory, with no external files, packages, simulator calls or random globals.

The main improvements over the early baseline were landing-phase memory, landing support and hazard forecasts, waiting or reversing when the next row cannot be reached, and explicit completed-igloo routing. Bear-safe entry also needed a narrow shore target and position correction before pressing UP.

Matched isolated development episodes used the same explicit seeds and 50000-decision guard for retained candidate_v2.py and final candidate_v7a.py:

| Seed | Retained return | Final return | Delta | Final decisions | Outcome |
|---|---:|---:|---:|---:|---|
| 0 | 5620 | 66940 | 61320 | 7309 | game over |
| 1 | 5940 | 35560 | 29620 | 3993 | game over |
| 7 | 5160 | 36630 | 31470 | 4375 | game over |
| 8 | 5540 | 39890 | 34350 | 4159 | game over |

Mean return increased from 5565 to 44755, with four gains and no incomplete pairs. The data are adaptive development results; the supervisor owns hidden final validation. Identical repeated incumbent episodes were used to match guards and reproduce behavior, not counted as independent evidence.

Four replay recipes and versioned predicates are retained in cases.json and case_tests_v1.py/case_tests_v2.py. The final candidate passed all four against the preceding v6a source. The preceding source passed two and was unknown at the horizon on two. No setup mismatch or unknown was counted as a pass. The planned comparison of the same suite with the retained v2 source could not run after storage exhaustion; its errors are preserved.

Predeclared action rankings are retained in jump_decisions.json, edge_decisions.json, entry_decisions.json, entry_decisions_v2.json, bear_decisions.json and stall_decisions_v2.json. They include falsified models and unknown orderings. The refined door model passed all 21 tested pair rankings; a naive ice-center model failed 13 of 28. Local utility rankings and replay-conditioned cases were never treated as whole-episode value proofs.

Experiments stopped at the public history limit: 536870812 of 536870912 bytes, with no live sessions or checkpoints. Further resets and steps were rejected and background jobs cancelled by the supervisor. There was remaining wall time and frame budget. More seeds, pair-aware narrow-floe forecasts, better control-speed memory, fish targeting and planning over the following jump could have been useful; untested edits were not promoted. STOP.json records this resource stop.
