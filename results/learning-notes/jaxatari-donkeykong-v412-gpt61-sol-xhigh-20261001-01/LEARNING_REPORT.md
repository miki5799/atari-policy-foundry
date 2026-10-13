# Final policy and development evidence

The designated entry is `policy.py`, identical to retained candidate v28. SHA-256: `6d77f02a6dfb3765cf1d5847a9a7de4e71d38a2592e749d9038eac2682be4f08`. It is a standalone Python controller with instance memory and no imports, file access, experiment calls, or external resources. The isolated evaluator successfully loaded the final entry.

The controller follows empirically climbable barrel ladders, collects the hammer, waits outside a falling-barrel corridor, and leaves its farming position before the hammer expires. Rivet navigation sweeps each ramp, estimates fireball motion from successive public boxes, chooses later-screen ladders using retained screen-count memory, and turns a held hammer according to its observed position. Lives and phase changes reset controller state while preserving screen progression.

## Matched complete episodes

Both policies used explicit seeds and the same 15000-decision guard. Every episode ended at native game over; none were guard-censored or failed.

| Seed | Previous policy v27 | Final policy v28 | Delta |
| --- | ---: | ---: | ---: |
| 0 | 52700 | 66200 | 13500 |
| 1 | 52700 | 66200 | 13500 |
| 2 | 52700 | 66200 | 13500 |
| 3 | 52700 | 66200 | 13500 |

The final episodes took 6857 decisions and 27428 native frames each. The comparison has four gains, no losses or ties, and mean gain 13500. Sources: `eval_v27.json`, `eval_v27_broad.json`, `eval_v28.json`, `eval_final_broad.json`, `eval_final_combined.json`, and `final_comparison.json`.

These are adaptive development data. All four seeds produced identical observed trajectories, so the repeated results are reproducibility evidence, not independent generalization evidence. Final seeds were inaccessible. HNS was unavailable.

## Executable repairs and model checks

`repair_cases.json`, `case_tests.py`, and `run_repairs.py` define eight recipes with version-1 public-observation predicates. `repairs_v28.jsonl` compares fresh v27/v28 policies conditioned on each replayed public prefix. All setups matched, with no unknown outcomes or local regressions. Seven contracts pass for both policies; the late top-rivet ascent contract fails for both. That unresolved counterexample remains in the collection. Natural arrivals and complete episodes determine final selection.

The earlier comparison `repairs_v20.jsonl` records a local hammer-expiry improvement over v19 with no other regressions. Declared action rankings and reports include `decision_fireball.json` and `decision_hammer_expiry_v2.json`: the tested timing alternatives rank correctly, with overlapping prediction intervals explicitly unknown. Failed predictions are retained. In particular, merely departing and standing still also died later; the successful declared departure includes a jump and climbing handoff.

`decision_late_top_ascent.json` is limited: its scalar favors short-horizon survival even when UPFIRE prevents climbing, and another branch ends before a pending death decrements Lives. Inspection therefore rejects those utilities as evidence of successful ascent. The explicit contracts and complete episodes remain the progress criteria.

## Rejected changes and remaining failure

Later-screen fireballs can reverse away from the fixed reflected-patrol model. Pursuit, gap interaction, or another mechanism remains uncertain. Tested alternatives include inner and outer ladders, direction-confirmed hammer control, timed jumps around approaching enemies, single jump pulses over removed rivets, excluding passed barrels from jump danger, longer hammer farming, and combinations of those changes.

Tested candidates v29 through v33 and v35 through v37 did not exceed final v28's complete return on matched seed 0. Several repairs improved a local arrival or preserved a life but exposed another later failure and reduced total return. v35 and v36 tied the incumbent without adding reward; they did not replace it. Source snapshots and evaluation reports retain these counterexamples.

Final v28 still loses lives on later rivet approaches and an upper ladder ascent. The remaining 36901 native frames cannot cover an 18440-frame late-case replay, counterfactual checks, a roughly 27428-frame complete candidate episode, and transfer validation. `STOP.json` records the budget and the expected benefit of further work. Unused development seeds are not the stopping reason.
