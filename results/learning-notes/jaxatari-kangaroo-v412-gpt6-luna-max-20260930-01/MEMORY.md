# Kangaroo run memory

## Final selection

- `policy.py` is v10 (SHA-256 `4bc986bfc5f7436ec5284b72b38a06c780a4e09e6ffcc209c6ac8cb8a275db67`). It keeps v2's observation-only platform/ladder routing and pulsed fire, and changes falling-coconut avoidance to choose the side away from the coconut and persist that dodge for three decisions.
- Complete evaluator episodes, max_steps=3000, seeds 0–5: v10 returned 4,100 and ended `game_over` on every seed. Matched v2 returned 4,100 and also ended `game_over`; v10 used 1,096 decisions versus v2's 1,105 on each seed. See `eval_final.json`, `eval_v10_broad.json`, `eval_v2_broad.json`, `comparison_v2_final.json`, and `comparison_v2_v10_broad.json`. These are adaptive development results, not hidden validation.
- v2 beat v1 by 1,700 return on all paired seeds 0–5 (v1: 2,400; v2: 4,100), all complete `game_over` episodes. See `comparison_v1_v2.json` and `comparison_v1_v2_broad.json`.
- v3 tied v2 on return across seeds 0–5 but took 89 more decisions per episode. v2 remains the benchmark SHA `db673d530c9c91f8e2f0dba95a3a96bd8e45f59486151e19603bfda417daa6ad`.

## Repair evidence

- `repair_cases.json` and versioned predicates in `repair_tests.py` define three reproducible cases. v10 versus v2: both pass screen 2 rescue (success at decision 350 for v10 and 359 for v2; handoff completes at 354 and 363); both pass screen 3 first-fruit handoff at decision 74; on the seeded falling-coconut window, v2 loses a life after 4 decisions and v10 passes the 8-decision dodge contract. Reports: `repair_results_v10.jsonl`.
- In `screen3_coconut_probe_report.json`, the public checkpoint had player (131,100), falling coconut (133,81). `DOWNLEFT` for 8 decisions preserved both lives; `UPLEFT`, left/right, `UPRIGHT`, and `NOOP` each lost one. A first v9 edit chose a route-facing down-right dodge and still failed; v10 instead moves away from the falling coconut and keeps the dodge direction active.
- `screen3_path_probe_report.json` predeclared route-utility intervals. From the natural mid-route checkpoint, the right contour measured 65 and survived, a longer right hold measured 57 and survived, and both left routes measured -959 with a life loss. The predicted right contour was the best tested choice; no wrong resolved pair, two pairs remained uncertain. This supports a local route choice, not a whole-episode rescue claim.
- General non-adjacent graph links regressed full return (v4: 2,400); screen 3 shortcut variants v7/v8 returned 3,800. Preserve these counterexamples with their candidate files and eval JSONs.

## Remaining limitation

- The selected policy still ends these episodes at 4,100 with game over before completing screen 3. Several right-side screen 3 branches reached higher logs, but later coconut/monkey contact or route stalls prevented a full rescue. Extra fruit/bell collection and a reliable screen 3 route remain unproven.
