# Kangaroo frozen-policy transfer results

Four unchanged policies, repeat4/sticky0/no startup NOOPs; up to 800K native frames per cell. The three original base returns reproduced exactly; v4.1.2 has a new 800K control.

| Condition | Free | Rollout | A3.2 | v4.1.2 (20M-cap run) |
|---|---:|---:|---:|---:|
| base | 1,023,100 | 955,900 | 988,500 | 992,600 |
| center_ladders | 2,200 | 2,200 | 2,200 | 2,200 |
| invert_ladders | 0 | 1,300 | 3,000 | 600 |
| four_ladders | 1,153,300 | 0 | 0 | 0 |
| spawn_on_second_floor | 2,500 | 2,500 | 2,500 | 4,300 |
| high_thrown_coconuts | 9,300 | 955,900 | 988,500 | 992,600 |
| no_thrown_coconut | 1,023,100 | 955,900 | 988,500 | 992,600 |

## Frames and progression

Cells show native frames / completed layout transitions. Natural game over stops a cell early.

| Condition | Free | Rollout | A3.2 | v4.1.2 (20M-cap run) |
|---|---:|---:|---:|---:|
| base | 800,000 / 529 | 800,000 / 511 | 800,000 / 520 | 800,000 / 458 |
| center_ladders | 2,217 / 1 | 2,221 / 1 | 2,281 / 1 | 2,239 / 1 |
| invert_ladders | 800,000 / 0 | 3,586 / 0 | 4,378 / 1 | 2,785 / 0 |
| four_ladders | 800,000 / 607 | 800,000 / 0 | 2,832 / 0 | 800,000 / 0 |
| spawn_on_second_floor | 2,366 / 1 | 2,516 / 1 | 2,370 / 1 | 2,873 / 2 |
| high_thrown_coconuts | 9,974 / 4 | 800,000 / 511 | 800,000 / 520 | 800,000 / 458 |
| no_thrown_coconut | 800,000 / 529 | 800,000 / 511 | 800,000 / 520 | 800,000 / 458 |

Values are bounded raw returns. See RESULTS.json for natural/horizon endings, native frames, layout transitions, life losses and the first actual object-observation difference.

Evaluation consumption: 12,042,638 native frames; 448 qualification frames total; zero learning/model calls. Frozen runtime and policies verified unchanged.

The raw rescues field is not a valid event count: a one-native-frame pulse is missed by action-repeat4 sampling. Reported progression uses completed layout transitions instead. No new simulation was used to derive this report.

One deterministic trajectory per cell and one original learner per policy: descriptive transfer evidence, no causal method-superiority claim. The initial zero-action outer-sandbox setup failure remains separate; all original IDs retained.

The pinned runtime terminates only when lives <= 0 and player y == 188. Free on inverted ladders and Rollout/v4.1.2 on four ladders lose lives repeatedly but reach the cap with zero points; these are stalled trajectories, not successful survival.

## Public perception and pipeline

Previously: base native state → object sensor → frozen policy → action → repeat4 environment step. Here: modded native state → the same object sensor → the same frozen policy → action → repeat4 modded environment step. The policy receives no mod label or privileged state. Sticky0 and the Seatbelt policy worker are unchanged.

Each policy has a base control before its modified cells; the three original base reproduction gates passed. The v4.1.2 column uses the same qualified runtime and settings. Coordinates, counts and trajectories change in the existing object schema. Qualification fixtures are never fed to a candidate policy. Actual trace differences are retained in RESULTS.json.

| Mod | Public change | First different observation |
|---|---|---|
| center_ladders | Ladder x positions 132/20/132 → 76/76/76 | Decision 0 |
| invert_ladders | Mirrored Ladder positions; Bell moves too | Decision 0 |
| four_ladders | Ladder count 3 → 4 | Decision 0 |
| spawn_on_second_floor | Player y 148 → 52 | Decision 0 |
| high_thrown_coconuts | ThrownCoconut vertical coordinates change (e.g. y 121 → 104) | Decision 181 |
| no_thrown_coconut | ThrownCoconut object absent at the first natural throw | Decision 181 |

All policies have the same action prefix through their first public-observation difference. Decision 0 denotes the initial observation. No renderer input or pixel-only change is used.

## Interpretation

Free identifies screens from platform counts; Rollout, A3.2 and v4.1.2 use ladder counts. The extra-ladder result is consistent with that source-level distinction. All four policies fail to sustain progression with centered/inverted ladders or changed spawn. A competent reference policy was not evaluated, so altered difficulty or reachability is not separated from route brittleness. These are mechanistic interpretations, without an ablation establishing causality.

## Hazard action comparison

| Mod | Policy | First action difference from base |
|---|---|---|
| high_thrown_coconuts | free | 725 |
| high_thrown_coconuts | rollout | None: identical full sequence |
| high_thrown_coconuts | a32 | None: identical full sequence |
| high_thrown_coconuts | v412 | None: identical full sequence |
| no_thrown_coconut | free | None: identical full sequence |
| no_thrown_coconut | rollout | None: identical full sequence |
| no_thrown_coconut | a32 | None: identical full sequence |
| no_thrown_coconut | v412 | None: identical full sequence |

Frozen policies: recent Free, recent Rollout, historical A3.2, and historical v4.1.2 from the 24,846,100-point / 20M-frame run. v4.1.2 consumed 4,004,531 learning frames under a 20M learning cap; the column label identifies its source cohort. Per-column reservations and source identities remain in RESULTS.json and RESERVATION_V412.json.

The historical v4.1.2 result used a 25× longer evaluation cap (20M versus 800K frames). Its matched-cap base control here is 992,600.


## Figures

- [Score retention](figures/01_score_retention.png): compare each mod with the same policy's base at the matched cap.
- [Duration and progression](figures/02_duration_and_progression.png): separate early game-over from capped, zero-progress stalls.
- [Hazard inputs and actions](figures/03_hazard_input_and_actions.png): distinguish changed object input from changed action sequences.

[Captions, editable SVG exports and Matplotlib source](figures/README.md). Figures use retained evidence only, with no new evaluation or uncertainty estimation.
