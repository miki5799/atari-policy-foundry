# Kangaroo frozen-policy transfer results

Three unchanged policies, repeat4/sticky0/no startup NOOPs;800K native frames per cell. All original base returns reproduced exactly.

| Condition | Free | Rollout | A3.2 |
|---|---:|---:|---:|
| base | 1,023,100 | 955,900 | 988,500 |
| center_ladders | 2,200 | 2,200 | 2,200 |
| invert_ladders | 0 | 1,300 | 3,000 |
| four_ladders | 1,153,300 | 0 | 0 |
| spawn_on_second_floor | 2,500 | 2,500 | 2,500 |
| high_thrown_coconuts | 9,300 | 955,900 | 988,500 |
| no_thrown_coconut | 1,023,100 | 955,900 | 988,500 |

## Frames and progression

Cells show native frames / completed layout transitions. Natural game over stops a cell early.

| Condition | Free | Rollout | A3.2 |
|---|---:|---:|---:|
| base | 800,000 / 529 | 800,000 / 511 | 800,000 / 520 |
| center_ladders | 2,217 / 1 | 2,221 / 1 | 2,281 / 1 |
| invert_ladders | 800,000 / 0 | 3,586 / 0 | 4,378 / 1 |
| four_ladders | 800,000 / 607 | 800,000 / 0 | 2,832 / 0 |
| spawn_on_second_floor | 2,366 / 1 | 2,516 / 1 | 2,370 / 1 |
| high_thrown_coconuts | 9,974 / 4 | 800,000 / 511 | 800,000 / 520 |
| no_thrown_coconut | 800,000 / 529 | 800,000 / 511 | 800,000 / 520 |

Values are bounded raw returns. See RESULTS.json for natural/horizon endings, native frames, layout transitions, life losses and the first actual object-observation difference.

Evaluation consumption: 8,834,741 native frames;448 qualification frames total; zero learning/model calls. Frozen runtime and policies verified unchanged.

The raw rescues field is not a valid event count: a one-native-frame pulse is missed by action-repeat4 sampling. Reported progression uses completed layout transitions instead. No new simulation was used to derive this report.

One deterministic trajectory per cell and one original learner per condition: descriptive transfer evidence, no causal method-superiority claim. The initial zero-action outer-sandbox setup failure remains separate; all original IDs retained.

The pinned runtime terminates only when lives <= 0 and player y == 188. Free on inverted ladders and Rollout on four ladders lose lives repeatedly but reach the cap with zero points; these are stalled trajectories, not successful survival.

## Public perception and pipeline

Previously: base native state → object sensor → frozen policy → action → repeat4 environment step. Here: modded native state → the same object sensor → the same frozen policy → action → repeat4 modded environment step. The policy receives no mod label or privileged state. Sticky0 and the Seatbelt policy worker are unchanged.

Conditions run in fixed order, with all three base reproduction gates before modified cells. Coordinates, counts and trajectories change in the existing object schema. Qualification fixtures are never fed to a candidate policy. Actual trace differences are retained in RESULTS.json.

| Mod | Public change | First different observation |
|---|---|---|
| center_ladders | Ladder x positions 132/20/132 → 76/76/76 | Decision 0 |
| invert_ladders | Mirrored Ladder positions; Bell moves too | Decision 0 |
| four_ladders | Ladder count 3 → 4 | Decision 0 |
| spawn_on_second_floor | Player y 148 → 52 | Decision 0 |
| high_thrown_coconuts | ThrownCoconut y 121 → 104 at the first natural throw | Decision 181 |
| no_thrown_coconut | ThrownCoconut object absent at the first natural throw | Decision 181 |

All policies have the same action prefix through their first public-observation difference. Decision 0 denotes the initial observation. No renderer input or pixel-only change is used.

## Interpretation

Free identifies screens from platform counts; Rollout and A3.2 use ladder counts. The extra-ladder result is consistent with that source-level distinction. All three fail to sustain progression with centered/inverted ladders or changed spawn. A competent reference policy was not evaluated, so altered difficulty or reachability is not separated from route brittleness. These are mechanistic interpretations, without an ablation establishing causality.

## Hazard action comparison

| Mod | Policy | First action difference from base |
|---|---|---|
| high_thrown_coconuts | free | 725 |
| high_thrown_coconuts | rollout | None: identical full sequence |
| high_thrown_coconuts | a32 | None: identical full sequence |
| no_thrown_coconut | free | None: identical full sequence |
| no_thrown_coconut | rollout | None: identical full sequence |
| no_thrown_coconut | a32 | None: identical full sequence |
